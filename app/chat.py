from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from langchain_groq import ChatGroq
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from app.tools import get_policy_info, submit_claim
from app.models import db, Session, ConversationHistory, LlmLog
import os
import json

chat_bp = Blueprint('chat', __name__)

# Define the tools available to the agent
tools = [get_policy_info, submit_claim]

# Define the prompt template for the agent
prompt = PromptTemplate.from_template("""
You are a helpful insurance assistant. Your goal is to assist users with their insurance-related queries.
You have access to the following tools:
{tools}
Use the following format:
Question: the input question you must answer
Thought: you should always think about what to do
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
    user_id = get_jwt_identity()
    return jsonify({'user_id': user_id, 'type': type(user_id).__name__})


@chat_bp.route('/chat', methods=['POST'])
@jwt_required()
def chat():
    data = request.get_json()
    query = data.get('query')
    user_id = int(get_jwt_identity())

    if not query:
        return jsonify({'error': 'Query is required'}), 400

    # 1. Preprocessing (Guardrailing and Intent Identification)
    # A simple guardrail to prevent out-of-scope questions. We can use an LLM call here for more complex scenarios.
    domain_keywords = ["policy", "claim", "insurance", "coverage", "customer"]
    non_insurance_keywords = ["weather", "joke", "recipe", "sports", "music", "movie"]

    if any(keyword in query.lower() for keyword in non_insurance_keywords):
        return jsonify({'response': "I'm sorry, I can only assist with insurance-related questions."}), 400
    if not any(keyword in query.lower() for keyword in domain_keywords):
        return jsonify({'response': "I'm sorry, I can only assist with insurance-related questions. Please ask about policies, claims, coverage, or customer information."}), 400

    llm = ChatGroq(temperature=0, groq_api_key=os.getenv("GROQ_API_KEY"), model_name="openai/gpt-oss-20b")

    # Create the agent
    agent = create_react_agent(llm, tools, prompt)
    agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True, handle_parsing_errors=True)

    # 2. Orchestration
    try:
        result = agent_executor.invoke({"input": query})
        response = result.get('output', "No output from agent.")
    except Exception as e:
        return jsonify({'error': str(e)}), 500

    # 3. Response Formatting
    formatted_response = {"response": response}
    if isinstance(response, dict):
        formatted_response = {"response": json.dumps(response, indent=2), "format": "json"}
    elif isinstance(response, list):
        formatted_response = {"response": json.dumps(response, indent=2), "format": "json"}

    # 4. Logging and Sending back from API
    session = Session(user_id=user_id, session_token=os.urandom(24).hex())
    db.session.add(session)
    db.session.commit()

    conversation = ConversationHistory(session_id=session.id, question=query, answer=json.dumps(formatted_response))
    db.session.add(conversation)

    llm_log = LlmLog(
        session_id=session.id,
        request_payload=json.dumps({"input": query}),
        response_payload=json.dumps(result),
        cost=None
    )
    db.session.add(llm_log)
    db.session.commit()

    return jsonify(formatted_response)
