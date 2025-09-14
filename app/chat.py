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
Use the following format:
Question: the input question you must answer
Thought: you should always think about what to do
Instructions: 
1. DO NOT assume any format or information. 
2. DO NOT make up answers - if you don't know, say "I don't know".
3. Provide only the argument values to the tools instead of key=value format. 
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!

Question: {input}
Thought:{agent_scratchpad}
""")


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

        # 1. Preprocessing (Guardrailing and Intent Identification)
        domain_keywords = ["policy", "claim", "insurance", "coverage", "customer", "premium",
                           "deductible", "auto", "home", "life", "health", "accident", "damage"]
        non_insurance_keywords = ["weather", "joke", "recipe", "sports", "music", "movie",
                                  "politics", "entertainment", "cooking", "travel"]

        query_lower = query.lower()

        # Block clearly non-insurance queries
        if any(keyword in query_lower for keyword in non_insurance_keywords):
            logger.info(f"Blocked non-insurance query from user {user_id}: {query}")
            response = {'response': "I'm sorry, I can only assist with insurance-related questions."}
            return jsonify(response), 400

        # Require at least one insurance domain keyword for specific queries
        if len(query.split()) > 3 and not any(keyword in query_lower for keyword in domain_keywords):
            logger.info(f"Blocked potentially out-of-domain query from user {user_id}: {query}")
            response = {'response': "I'm sorry, I can only assist with insurance-related questions. Please ask about policies, claims, coverage, or customer information."}
            return jsonify(response), 400

        logger.info(f"Query passed guardrails for user {user_id}")

        # Get or create active session
        active_session = Session.get_active_session(user_id)
        if not active_session:
            # Create new session
            session_token = secrets.token_urlsafe(32)
            expires_at = (datetime.now(timezone.utc) + timedelta(hours=8)).isoformat()

            active_session = Session.create_session(
                user_id,
                session_token,
                expires_at,
                request.environ.get('HTTP_X_FORWARDED_FOR', request.environ.get('REMOTE_ADDR')),
                request.environ.get('HTTP_USER_AGENT', '')
            )
        else:
            # Update last activity
            Session.update_last_activity(active_session['id'])

        # Initialize LLM
        llm = ChatGroq(temperature=0, groq_api_key=os.getenv("GROQ_API_KEY"), model_name=model_name)

        # Create the agent
        agent = create_react_agent(llm, tools, prompt)
        agent_executor = AgentExecutor(
            agent=agent,
            tools=tools,
            verbose=True,
            max_iterations=3,
            handle_parsing_errors=True,
            max_execution_time=60
        )

        logger.info(f"Agent created for user {user_id}, processing query")

        # 2. Orchestration
        agent_start_time = time.time()
        result = agent_executor.invoke({"input": query})
        agent_end_time = time.time()

        response = result.get('output', "I apologize, but I wasn't able to process your request. Please try rephrasing your question.")

        logger.info(f"Agent response generated for user {user_id}, length: {len(response)}")

        # 3. Response Formatting
        formatted_response = {"response": response}
        if isinstance(response, dict):
            formatted_response = {"response": json.dumps(response, indent=2), "format": "json"}
        elif isinstance(response, list):
            formatted_response = {"response": json.dumps(response, indent=2), "format": "json"}

        # Calculate response time
        total_time_ms = int((time.time() - start_time) * 1000)
        agent_time_ms = int((agent_end_time - agent_start_time) * 1000)

        # 4. Logging and Database Storage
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
                    "estimated_input_tokens": len(query.split()) * 1.3,  # Rough estimate
                    "estimated_output_tokens": len(response.split()) * 1.3
                },
                response_time_ms=agent_time_ms,
                success=True
            )

            logger.info(f"Conversation and LLM log stored for user {user_id} (conversation_id: {conversation['id']}, log_id: {llm_log['id']})")

        except Exception as db_error:
            logger.error(f"Database logging failed for user {user_id}: {db_error}")

        logger.info(f"Chat request completed successfully for user {user_id} in {total_time_ms}ms")

        # Add metadata to response
        formatted_response['metadata'] = {
            'response_time_ms': total_time_ms,
            'session_id': active_session['id'],
            'timestamp': datetime.now(timezone.utc).isoformat()
        }

        return jsonify(formatted_response), 200

    except Exception as e:
        error_time_ms = int((time.time() - start_time) * 1000)
        logger.error(f"Chat request failed for user {user_id}: {str(e)}")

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
                        response_payload=json.dumps({"error": str(e)}),
                        model_used=model_name,
                        response_time_ms=error_time_ms,
                        success=False,
                        error=str(e)
                    )
            except:
                pass  # Don't let logging errors compound the original error

        return jsonify({'error': 'I apologize, but I encountered an error processing your request. Please try again.'}), 500


@chat_bp.route('/history', methods=['GET'])
@jwt_required()
def get_conversation_history():
    """Get conversation history for the current user's active session"""
    try:
        user_id = int(get_jwt_identity())

        # Get active session
        active_session = Session.get_active_session(user_id)
        if not active_session:
            return jsonify({'conversations': []}), 200

        # Get conversation history for the session
        conversations = ConversationHistory.get_session_history(active_session['id'])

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
            'session_id': active_session['id']
        }), 200

    except Exception as e:
        logger.error(f"History retrieval failed: {str(e)}")
        return jsonify({'error': 'Failed to retrieve conversation history'}), 500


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
