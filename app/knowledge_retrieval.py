from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from groq import Groq
import os
import json
from app.models import db, Session, ConversationHistory, LlmLog

knowledge_retrieval_bp = Blueprint('knowledge_retrieval', __name__)

@knowledge_retrieval_bp.route('/ask', methods=['POST'])
@jwt_required()
def ask_question():
    data = request.get_json()
    question = data.get('question')
    user_id = get_jwt_identity()

    if not question:
        return jsonify({'error': 'Question is required'}), 400

    # Create a new session for the user
    session = Session(user_id=user_id, session_token=os.urandom(24).hex())
    db.session.add(session)
    db.session.commit()

    try:
        client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
        
        request_payload = {
            "messages": [{"role": "user", "content": question}],
            "model": "llama3-8b-8192",
        }

        chat_completion = client.chat.completions.create(**request_payload)
        
        answer = chat_completion.choices[0].message.content
        response_payload = chat_completion.model_dump_json()

        # Log conversation history
        conversation = ConversationHistory(session_id=session.id, question=question, answer=answer)
        db.session.add(conversation)

        # Log LLM interaction
        llm_log = LlmLog(
            session_id=session.id,
            request_payload=json.dumps(request_payload),
            response_payload=response_payload,
            cost=chat_completion.usage.total_tokens * 0.0000001  # Example cost calculation
        )
        db.session.add(llm_log)
        
        db.session.commit()

        return jsonify({'answer': answer})

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
