from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from langchain_groq import ChatGroq
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from app.tools import get_policy_info, get_policy_by_id, submit_claim, get_claim_status, get_customer_claims
from app.models import User, Session, ConversationHistory, LLMLog
import os
import json
import chromadb
import logging
import time
from datetime import datetime, timezone, timedelta
import secrets
from app.prompts import sample_data

chat_bp = Blueprint('chat', __name__)
logger = logging.getLogger('insuragenie.chat')
model_name = "llama-3.1-8b-instant"

# Initialize ChromaDB and embedding model for document queries
try:
    # Disable ChromaDB telemetry to prevent network issues
    import os
    os.environ["ANONYMIZED_TELEMETRY"] = "False"

    chroma_client = chromadb.PersistentClient(path="./chroma_db")
    collection = chroma_client.get_or_create_collection("documents")

    # Import sentence_transformers only when needed
    try:
        from sentence_transformers import SentenceTransformer
        embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        logger.info("SentenceTransformer model loaded successfully")
    except ImportError:
        logger.warning("SentenceTransformer not available - document queries will be disabled")
        embedding_model = None

    logger.info("ChromaDB initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize ChromaDB: {e}")
    chroma_client = None
    collection = None
    embedding_model = None

# Define the tools available to the agent
tools = [get_policy_info, get_policy_by_id, submit_claim, get_claim_status, get_customer_claims]

# Define the prompt template for the agent
prompt = PromptTemplate.from_template("""
You are a helpful insurance assistant. Your goal is to assist users with their insurance-related queries.
You have access to the following tools:
{tools}
----------------------------------------------------
Understand the following strucure of sample data:
Sample Policy strucutre: {{
  "id": 1,
  "policy_id": "POL001",
  "customer_id": 1,
  "customer_name": "John Doe",
  "policy_type": "Auto",
  "coverage_amount": 50000.0,
  "premium": 1200.0,
  "start_date": "2023-01-01",
  "end_date": "2024-01-01",
  "status": "Active",
  "deductible": 500.0,
  "vehicle_info":{{
    "make": "Toyota",
    "model": "Camry",
    "year": 2020,
    "vin": "1HGBH41JXMN109186",
    "license_plate": "ABC-1234"
  }},
  "created_at": "2023-01-15T08:30:00Z",
  "updated_at": "2023-01-15T08:30:00Z"
}}

Sample Claim structure: {{
  "id": 1,
  "claim_id": "CLM001",
  "policy_id": "POL001",
  "customer_id": 1,
  "claim_type": "Collision",
  "description": "Minor fender bender at intersection. Rear bumper damage.",
  "amount_claimed": 2500.0,
  "amount_approved": 2200.0,
  "status": "Approved",
  "date_filed": "2023-08-15T14:30:00Z",
  "date_processed": "2023-08-22T10:15:00Z",
  "adjuster": "Sarah Martinez",
  "incident_details": {{
    "date_of_incident": "2023-08-10T17:45:00Z",
    "location": "Main St & Oak Ave intersection",
    "weather_conditions": "Clear",
    "police_report": "PR-2023-081001",
    "witnesses": [
      "Emily Davis",
      "Michael Chen"
    ]
  }},
  "created_at": "2023-08-15T14:30:00Z",
  "updated_at": "2023-08-22T10:15:00Z"
}}

Sample document structure: {{
  "id": 1,
  "filename": "policy_terms_auto.pdf",
  "original_filename": "Auto_Insurance_Terms_2023.pdf",
  "file_path": "/uploads/doc_001_auto_terms.pdf",
  "content_hash": "sha256:a1b2c3d4e5f6789012345678901234567890abcdef",
  "uploaded_by": 1,
  "file_size": 245760,
  "upload_date": "2023-01-15T09:00:00Z",
  "document_type": "policy_terms",
  "related_policy": "POL001",
  "metadata": {{
    "pages": 12,
    "language": "en",
    "version": "2023.1"
  }}
}}                                     
-----------------------------------------------------
IMPORTANT BEHAVIOR GUIDELINES:

For CLAIM FILING requests:
- DO NOT try to fetch user information with tools
- ASK THE USER directly for: Policy ID, Customer ID, Claim Type, Description, Amount
- Example: "To file your claim, I need: 1) Your Policy ID (like POL001), 2) Your Customer ID, 3) Type of claim, 4) Description of incident, 5) Amount you're claiming"

For INFORMATION LOOKUP requests:
- Only use tools when user provides specific IDs
- Example: If user says "check policy POL001" then use get_policy_by_id with "POL001"

NEVER use placeholder values like "customer_id", "policy_id" in tool calls.
-----------------------------------------------------
Use the following format:
Question: the input question you must answer
Thought: you should always think about what to do
Instructions: 
1. When a user wants to file a claim, DO NOT use tools to try to find their information. Instead, ASK THE USER directly for the required details.
2. Only use tools when the user has PROVIDED you with specific values (like policy IDs, customer IDs, claim IDs).
3. DO NOT assume any information or make up values.
4. DO NOT call tools with placeholder values like "customer_id" or "policy_id" - only use actual values provided by the user.
5. For claim filing: Ask the user for their policy ID, customer ID, claim type, description, and amount. Only call submit_claim when you have all real values.
6. Provide only the argument values to the tools, not key=value format.
Action: the action to take, should be one of [{tool_names}] or just plain text.
Action Input: the input to the action or null if you are responding directly to the user.
Observation: the result of the action
Thought: I now know the final answer
Final Answer: the final answer to the original input question, directly to the user.

Begin!

Question: {input}
Thought:{agent_scratchpad}
""")


def classify_query(query, user_id):
    """
    Classify user query using LLM into GREETING, INSURANCE_QUERY, or OFF_TOPIC
    Returns tuple: (classification, classification_time_ms)
    """
    try:
        classification_llm = ChatGroq(temperature=0, groq_api_key=os.getenv("GROQ_API_KEY"), model_name="llama-3.1-8b-instant")
        
        classification_prompt = f"""
You are a query classifier for an insurance AI assistant. Analyze the user query and classify it into one of these categories:

1. GREETING - Simple greetings, hellos, or social pleasantries that don't require complex processing
2. INSURANCE_QUERY - Questions about insurance policies, claims, coverage, or related topics
3. OFF_TOPIC - Questions completely unrelated to insurance (weather, jokes, recipes, sports, etc.)

User query: "{query}"

Respond with ONLY the classification category (GREETING, INSURANCE_QUERY, or OFF_TOPIC) and nothing else.
"""

        classification_start = time.time()
        classification_result = classification_llm.invoke(classification_prompt)
        classification_content = classification_result.content.strip().upper()
        classification_time_ms = int((time.time() - classification_start) * 1000)
        
        logger.info(f"Query classified as '{classification_content}' for user {user_id} in {classification_time_ms}ms")
        
        return classification_content, classification_time_ms
        
    except Exception as e:
        logger.error(f"Classification failed for user {user_id}: {e}")
        return "INSURANCE_QUERY", 0  # Default fallback


def handle_off_topic_query(query, user_id, start_time):
    """Handle off-topic queries with polite redirection"""
    logger.info(f"Blocked off-topic query from user {user_id}: {query}")
    
    response = {
        'response': "I'm sorry, I can only assist with insurance-related questions. Please ask about policies, claims, coverage, or customer information, and I'll be happy to help!"
    }
    
    # Get or create session for logging
    active_session = get_or_create_session(user_id)
    total_time_ms = int((time.time() - start_time) * 1000)
    
    # Log the blocked query
    try:
        ConversationHistory.create_conversation(active_session['id'], query, json.dumps(response), total_time_ms)
        LLMLog.create_log(
            session_id=active_session['id'],
            request_payload=json.dumps({"input": query, "user_id": user_id, "type": "off_topic_blocked"}),
            response_payload=json.dumps(response),
            model_used="classification_blocker",
            response_time_ms=total_time_ms,
            success=True
        )
    except Exception as db_error:
        logger.error(f"Database logging failed for blocked query from user {user_id}: {db_error}")
        
    return jsonify(response), 400


def handle_greeting_query(query, user_id, start_time, classification_time_ms):
    """Handle greeting queries with direct personalized response"""
    logger.info(f"Greeting detected from user {user_id}: {query}")
    
    # Get user info for personalized greeting
    user = User.get_by_id(user_id)
    username = user.get('username', 'there') if user else 'there'
    
    greeting_response = f"Hello {username}! 👋 I'm InsuraGenie, your AI insurance assistant. How can I help you with your insurance needs today? I can assist you with:\n\n• Policy information and coverage details\n• Filing and checking claim status\n• Understanding your benefits\n• General insurance questions\n• Document queries\n\nWhat would you like to know about?"
    
    # Get or create active session for logging
    active_session = get_or_create_session(user_id)
    Session.update_last_activity(active_session['id'])
    
    # Calculate response time
    total_time_ms = int((time.time() - start_time) * 1000)
    formatted_response = {"response": greeting_response}
    
    # Log the greeting interaction
    try:
        conversation = ConversationHistory.create_conversation(
            active_session['id'],
            query,
            json.dumps(formatted_response),
            total_time_ms
        )
        
        llm_log = LLMLog.create_log(
            session_id=active_session['id'],
            request_payload=json.dumps({
                "input": query,
                "user_id": user_id,
                "type": "greeting",
                "classification_time_ms": classification_time_ms,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }),
            response_payload=json.dumps({
                "output": greeting_response,
                "type": "direct_greeting_response",
                "total_time_ms": total_time_ms
            }),
            model_used="direct_response",
            tokens_used={
                "input_tokens": len(query.split()),
                "output_tokens": len(greeting_response.split())
            },
            response_time_ms=total_time_ms,
            success=True
        )
        
        logger.info(f"Greeting logged for user {user_id} (conversation_id: {conversation['id']})")
        
    except Exception as db_error:
        logger.error(f"Database logging failed for greeting from user {user_id}: {db_error}")
    
    # Add metadata to response
    formatted_response['metadata'] = {
        'response_time_ms': total_time_ms,
        'classification_time_ms': classification_time_ms,
        'session_id': active_session['id'],
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'type': 'direct_greeting_response'
    }
    
    logger.info(f"Greeting response sent to user {user_id} in {total_time_ms}ms")
    return jsonify(formatted_response), 200


def get_or_create_session(user_id):
    """Get existing active session or create a new one"""
    active_session = Session.get_active_session(user_id)
    if not active_session:
        session_token = secrets.token_urlsafe(32)
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat()
        active_session = Session.create_session(
            user_id,
            session_token,
            expires_at,
            request.environ.get('HTTP_X_FORWARDED_FOR', request.environ.get('REMOTE_ADDR')),
            request.environ.get('HTTP_USER_AGENT', '')
        )
    return active_session


def process_with_agent(query, user_id, active_session, start_time):
    """Process insurance queries using the LangChain agent or direct LLM response"""
    logger.info(f"Processing insurance query with agent for user {user_id}")
    
    # Initialize LLM
    llm = ChatGroq(temperature=0, groq_api_key=os.getenv("GROQ_API_KEY"), model_name=model_name)
    
    # First, try to determine if this is a request that needs tools or just information
    needs_tools_prompt = f"""
Analyze this user query and determine if it requires using tools (database lookups) or if it can be answered directly with general information.

User query: "{query}"

Available tools: get_policy_info, get_policy_by_id, submit_claim, get_claim_status, get_customer_claims

Respond with ONLY:
- "TOOLS_NEEDED" if the user is providing specific IDs (like POL001, customer ID 123, claim ID CLM001) and wants to look something up
- "TOOLS_NEEDED" if the user is providing ALL required information to submit a claim
- "DIRECT_RESPONSE" if the user is asking how to do something, what information they need, or general questions

Examples:
"Help me file a claim" -> DIRECT_RESPONSE (need to ask for info first)
"Check policy POL001" -> TOOLS_NEEDED (has specific ID)
"Submit claim for policy POL001, customer 123, collision, car damage, $2500" -> TOOLS_NEEDED (has all info)
"What do I need to file a claim?" -> DIRECT_RESPONSE (general question)
"""
    
    try:
        classification_result = llm.invoke(needs_tools_prompt)
        needs_tools = classification_result.content.strip().upper() == "TOOLS_NEEDED"
        logger.info(f"Query classification for user {user_id}: {'TOOLS_NEEDED' if needs_tools else 'DIRECT_RESPONSE'}")
    except Exception as e:
        logger.warning(f"Classification failed for user {user_id}: {e}, defaulting to TOOLS_NEEDED")
        needs_tools = True
    
    if not needs_tools:
        # Handle with direct LLM response for information/guidance
        direct_prompt = f"""
You are a helpful insurance assistant. The user is asking for information or guidance about insurance processes.

User question: "{query}"

Provide a clear, helpful response. If they're asking about filing a claim, tell them exactly what information you need:
1) Policy ID (like POL001) 
2) Customer ID
3) Type of claim (e.g., "Collision", "Theft", "Fire")
4) Description of the incident (detailed text)  
5) Amount they're claiming

If they're asking about checking policies or claims, explain what IDs they need to provide.

Be direct, helpful, and specific about what information you need from them.
"""
        
        agent_start_time = time.time()
        try:
            result = llm.invoke(direct_prompt)
            response = result.content
            agent_end_time = time.time()
            
            logger.info(f"Direct LLM response generated for user {user_id}, length: {len(response)}")
            
        except Exception as e:
            logger.error(f"Direct LLM failed for user {user_id}: {e}")
            response = "I apologize, but I wasn't able to process your request. Please try rephrasing your question."
            agent_end_time = time.time()
            
    else:
        # Use agent for tool-requiring operations
        agent = create_react_agent(llm, tools, prompt)
        agent_executor = AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            max_iterations=3,
            handle_parsing_errors=True,
            max_execution_time=60
        )

        logger.info(f"Agent created for user {user_id}, processing query with tools")

        # Execute agent
        agent_start_time = time.time()
        try:
            result = agent_executor.invoke({"input": query})
            response = result.get('output', "I apologize, but I wasn't able to process your request. Please try rephrasing your question.")
            agent_end_time = time.time()
        except Exception as e:
            logger.error(f"Agent execution failed for user {user_id}: {e}")
            response = "I apologize, but I encountered an error processing your request. Please try again or provide more specific information."
            agent_end_time = time.time()
            result = {"output": response}

    logger.info(f"Response generated for user {user_id}, length: {len(response)}")

    # Format response
    formatted_response = {"response": response}
    if isinstance(response, dict):
        formatted_response = {"response": json.dumps(response, indent=2), "format": "json"}
    elif isinstance(response, list):
        formatted_response = {"response": json.dumps(response, indent=2), "format": "json"}

    # Calculate response times
    total_time_ms = int((time.time() - start_time) * 1000)
    agent_time_ms = int((agent_end_time - agent_start_time) * 1000)

    return formatted_response, {"output": response}, total_time_ms, agent_time_ms


def log_conversation_and_llm(active_session, query, formatted_response, result, total_time_ms, agent_time_ms, user_id, success=True, error=None):
    """Log conversation history and LLM usage to database"""
    try:
        # Store conversation history
        conversation = ConversationHistory.create_conversation(
            active_session['id'],
            query,
            json.dumps(formatted_response),
            total_time_ms
        )

        # Store LLM log with detailed information
        llm_log = LLMLog.create_log(
            session_id=active_session['id'],
            request_payload=json.dumps({
                "input": query,
                "user_id": user_id,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }),
            response_payload=json.dumps({
                "output": result,
                "formatted_response": formatted_response,
                "agent_time_ms": agent_time_ms,
                "total_time_ms": total_time_ms
            }),
            model_used=model_name,
            tokens_used={
                "estimated_input_tokens": len(query.split()) * 1.3,
                "estimated_output_tokens": len(str(result).split()) * 1.3
            },
            response_time_ms=agent_time_ms,
            success=success,
            error=str(error) if error else None
        )

        logger.info(f"Conversation and LLM log stored for user {user_id} (conversation_id: {conversation['id']}, log_id: {llm_log['id']})")
        return conversation, llm_log

    except Exception as db_error:
        logger.error(f"Database logging failed for user {user_id}: {db_error}")
        return None, None


@chat_bp.route('/test', methods=['POST'])
@jwt_required()
def test_jwt():
    """Simple test endpoint to verify JWT is working."""
    try:
        user_id = int(get_jwt_identity())
        logger.info(f"JWT test successful for user: {user_id}")

        # Verify user exists
        user = User.get_by_id(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        return jsonify({
            'user_id': user_id,
            'type': type(user_id).__name__,
            'username': user.get('username')
        }), 200

    except Exception as e:
        logger.error(f"JWT test failed: {e}")
        return jsonify({'error': str(e)}), 500


@chat_bp.route('/chat', methods=['POST'])
@jwt_required()
def chat():
    """Main chat endpoint with LangChain agent orchestration"""
    user_id = None
    query = None
    start_time = time.time()

    try:
        data = request.get_json()
        query = data.get('query')
        user_id = int(get_jwt_identity())

        logger.info(f"Chat request from user {user_id}: {query[:100] if query else 'Empty query'}...")

        if not query:
            logger.warning(f"Empty query from user {user_id}")
            return jsonify({'error': 'Query is required'}), 400

        # Verify user exists
        user = User.get_by_id(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        # 1. LLM-based Query Classification
        classification, classification_time_ms = classify_query(query, user_id)

        # 2. Handle different query types
        if classification == "OFF_TOPIC":
            return handle_off_topic_query(query, user_id, start_time)
        
        if classification == "GREETING":
            return handle_greeting_query(query, user_id, start_time, classification_time_ms)

        # 3. Process insurance queries with agent
        logger.info(f"Query classified as insurance-related for user {user_id}, proceeding with agent processing")

        # Get session_id from request data - don't auto-create sessions
        data = request.get_json()
        session_id = data.get('session_id') if data else None
        
        if not session_id:
            return jsonify({'error': 'Session ID is required'}), 400
            
        # Verify session exists and belongs to user
        session = Session.get_by_id(session_id)
        if not session or session['user_id'] != user_id:
            return jsonify({'error': 'Invalid session'}), 400
            
        # Update session activity
        Session.update_last_activity(session_id)
        active_session = session

        # Process with LangChain agent
        formatted_response, result, total_time_ms, agent_time_ms = process_with_agent(
            query, user_id, active_session, start_time
        )

        # 4. Log conversation and LLM usage
        log_conversation_and_llm(
            active_session, query, formatted_response, result, 
            total_time_ms, agent_time_ms, user_id
        )

        logger.info(f"Chat request completed successfully for user {user_id} in {total_time_ms}ms")

        # Add metadata to response
        formatted_response['metadata'] = {
            'response_time_ms': total_time_ms,
            'classification_time_ms': classification_time_ms,
            'session_id': active_session['id'],
            'timestamp': datetime.now(timezone.utc).isoformat()
        }

        return jsonify(formatted_response), 200

    except Exception as e:
        return handle_chat_error(e, user_id, query, start_time)


def handle_chat_error(error, user_id, query, start_time):
    """Handle chat endpoint errors with proper logging"""
    error_time_ms = int((time.time() - start_time) * 1000)
    logger.error(f"Chat request failed for user {user_id}: {str(error)}")

    # Log error to database if we have session info
    if user_id and query:
        try:
            active_session = Session.get_active_session(user_id)
            if active_session:
                LLMLog.create_log(
                    session_id=active_session['id'],
                    request_payload=json.dumps({
                        "input": query,
                        "user_id": user_id,
                        "error_timestamp": datetime.now(timezone.utc).isoformat()
                    }),
                    response_payload=json.dumps({"error": str(error)}),
                    model_used=model_name,
                    response_time_ms=error_time_ms,
                    success=False,
                    error=str(error)
                )
        except:
            pass  # Don't let logging errors compound the original error

    return jsonify({'error': 'I apologize, but I encountered an error processing your request. Please try again.'}), 500


@chat_bp.route('/history', methods=['GET'])
@jwt_required()
def get_conversation_history():
    """Get conversation history for a specific session"""
    try:
        user_id = int(get_jwt_identity())
        
        # Get session_id from query parameters
        session_id = request.args.get('session_id')
        if not session_id:
            return jsonify({'error': 'Session ID is required'}), 400
            
        try:
            session_id = int(session_id)
        except ValueError:
            return jsonify({'error': 'Invalid session ID format'}), 400

        # Verify session exists and belongs to user
        session = Session.get_by_id(session_id)
        if not session or session['user_id'] != user_id:
            return jsonify({'error': 'Session not found or access denied'}), 404

        # Get conversation history for the specific session
        conversations = ConversationHistory.get_session_history(session_id)

        # Format conversations for response
        formatted_conversations = []
        for conv in conversations:
            try:
                answer_data = json.loads(conv['answer'])
                response_text = answer_data.get('response', conv['answer'])
            except (json.JSONDecodeError, AttributeError):
                response_text = conv['answer']

            formatted_conv = {
                'id': conv['id'],
                'question': conv['question'],
                'answer': response_text,
                'timestamp': conv['timestamp'],
                'response_time_ms': conv.get('response_time_ms')
            }
            formatted_conversations.append(formatted_conv)

        return jsonify({
            'conversations': formatted_conversations,
            'session_id': session_id
        }), 200

    except Exception as e:
        logger.error(f"History retrieval failed: {str(e)}")
        return jsonify({'error': 'Failed to retrieve conversation history'}), 500


@chat_bp.route('/sessions', methods=['POST'])
@jwt_required()
def create_new_session():
    """Create a new session for the current user"""
    try:
        user_id = int(get_jwt_identity())
        
        # Create new session
        session_token = secrets.token_urlsafe(32)
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat()
        
        new_session = Session.create_session(
            user_id,
            session_token,
            expires_at,
            request.environ.get('HTTP_X_FORWARDED_FOR', request.environ.get('REMOTE_ADDR')),
            request.environ.get('HTTP_USER_AGENT', '')
        )
        
        return jsonify({
            'session': {
                'id': new_session['id'],
                'created_at': new_session['created_at'],
                'last_activity': new_session['last_activity'],
                'expires_at': new_session['expires_at']
            }
        }), 201
        
    except Exception as e:
        logger.error(f"Session creation failed: {str(e)}")
        return jsonify({'error': 'Failed to create session'}), 500


@chat_bp.route('/sessions/<int:session_id>', methods=['DELETE'])
@jwt_required()
def delete_session(session_id):
    """Delete a specific session"""
    try:
        user_id = int(get_jwt_identity())
        
        # Verify session belongs to user
        session = Session.get_by_id(session_id)
        if not session or session['user_id'] != user_id:
            return jsonify({'error': 'Session not found'}), 404
            
        # Deactivate session
        Session.deactivate_session(session_id)
        
        return jsonify({'message': 'Session deleted successfully'}), 200
        
    except Exception as e:
        logger.error(f"Session deletion failed: {str(e)}")
        return jsonify({'error': 'Failed to delete session'}), 500


@chat_bp.route('/sessions', methods=['GET'])
@jwt_required()
def get_user_sessions():
    """Get all sessions for the current user"""
    try:
        user_id = int(get_jwt_identity())

        # Clean up expired sessions first
        Session.cleanup_expired_sessions()

        # Get all active sessions for user
        sessions = Session.get_all(filters={'user_id': user_id, 'is_active': True})

        # Get conversation count for each session
        session_data = []
        for session in sessions:
            conversations = ConversationHistory.get_session_history(session['id'])

            session_info = {
                'id': session['id'],
                'created_at': session['created_at'],
                'last_activity': session['last_activity'],
                'expires_at': session['expires_at'],
                'conversation_count': len(conversations),
                'ip_address': session.get('ip_address'),
                'user_agent': session.get('user_agent', '')[:100]  # Truncated
            }
            session_data.append(session_info)

        return jsonify({'sessions': session_data}), 200

    except Exception as e:
        logger.error(f"Sessions retrieval failed: {str(e)}")
        return jsonify({'error': 'Failed to retrieve sessions'}), 500


@chat_bp.route('/query-documents', methods=['POST'])
@jwt_required()
def query_documents():
    """Query uploaded documents using ChromaDB"""
    try:
        if not collection or not embedding_model:
            return jsonify({'error': 'Document querying is not available'}), 503

        user_id = int(get_jwt_identity())
        data = request.get_json()
        query = data.get('query')

        if not query:
            return jsonify({'error': 'Query is required'}), 400

        logger.info(f"Document query from user {user_id}: {query}")

        # Generate query embedding
        query_embedding = embedding_model.encode([query]).tolist()[0]

        # Search documents
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=5
        )

        if not results['documents'][0]:
            return jsonify({
                'response': 'No relevant documents found for your query.',
                'documents': []
            }), 200

        # Format results
        documents = []
        for i, (doc, metadata) in enumerate(zip(results['documents'][0], results['metadatas'][0])):
            documents.append({
                'content': doc,
                'metadata': metadata,
                'relevance_score': 1.0 - results['distances'][0][i]  # Convert distance to similarity
            })

        return jsonify({
            'response': f'Found {len(documents)} relevant documents.',
            'documents': documents,
            'query': query
        }), 200

    except Exception as e:
        logger.error(f"Document query failed for user {user_id}: {str(e)}")
        return jsonify({'error': 'Document query failed'}), 500
