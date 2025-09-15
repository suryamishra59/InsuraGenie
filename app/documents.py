"""
Document management module for InsuraGenie
Handles PDF upload, text extraction, embedding, and ChromaDB storage using JSON database
"""

from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
import os
import hashlib
import PyPDF2
import chromadb
import uuid
import logging
from datetime import datetime, timezone

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

from app.models import User, Document
from app.logging_config import log_document_operation, log_database_operation, log_request_response

logger = logging.getLogger('insuragenie.documents')
document_bp = Blueprint('document', __name__)

# Initialize ChromaDB
try:
    # Disable ChromaDB telemetry to prevent network issues
    import os
    os.environ["ANONYMIZED_TELEMETRY"] = "False"
    
    chroma_client = chromadb.PersistentClient(path="./chroma_db")
    collection = chroma_client.get_or_create_collection("documents")
    logger.info("ChromaDB initialized successfully")
except Exception as e:
    logger.error(f"Failed to initialize ChromaDB: {e}")
    chroma_client = None
    collection = None

# Initialize embedding model
embedding_model = None
if SENTENCE_TRANSFORMERS_AVAILABLE:
    try:
        embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        logger.info("SentenceTransformer model loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load SentenceTransformer model: {e}")

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf'}


def allowed_file(filename):
    """Check if file has an allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def extract_text_from_pdf(file_path):
    """Extract text from PDF file."""
    try:
        logger.info(f"Extracting text from PDF: {file_path}")
        text = ""
        with open(file_path, 'rb') as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page in pdf_reader.pages:
                try:
                    page_text = page.extract_text()
                    text += page_text + "\n"
                except Exception as e:
                    logger.warning(f"Failed to extract text from page: {e}")
                    continue
        
        logger.info(f"Successfully extracted {len(text)} characters from PDF")
        log_document_operation('TEXT_EXTRACTION', file_path, None)
        return text
    except Exception as e:
        logger.error(f"Failed to extract text from PDF {file_path}: {e}")
        log_document_operation('TEXT_EXTRACTION', file_path, None, error=str(e))
        raise


def chunk_text(text, chunk_size=1000, overlap=200):
    """Split text into chunks for better embedding."""
    logger.info(f"Chunking text of length {len(text)} with chunk_size={chunk_size}, overlap={overlap}")
    
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        
        # Try to break at word boundaries
        if end < len(text):
            last_space = chunk.rfind(' ')
            if last_space > chunk_size * 0.8:  # If we find a space in the last 20%
                chunk = chunk[:last_space]
                end = start + last_space
        
        chunks.append(chunk.strip())
        start = end - overlap
    
    logger.info(f"Created {len(chunks)} chunks")
    return chunks


@document_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_document():
    """Upload and process a PDF document"""
    user_id = None
    filename = None

    try:
        user_id = int(get_jwt_identity())
        logger.info(f"Document upload request from user {user_id}")
        
        # Verify user exists
        user = User.get_by_id(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404

        if 'file' not in request.files:
            logger.warning(f"No file provided in upload request from user {user_id}")
            return jsonify({'error': 'No file provided'}), 400

        file = request.files['file']
        if file.filename == '':
            logger.warning(f"Empty filename in upload request from user {user_id}")
            return jsonify({'error': 'No file selected'}), 400

        if not file or not allowed_file(file.filename):
            logger.warning(f"Invalid file type uploaded by user {user_id}: {file.filename}")
            return jsonify({'error': 'Invalid file type. Only PDF files are allowed.'}), 400

        # Create uploads directory if it doesn't exist
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)

        # Generate unique filename
        file_extension = file.filename.rsplit('.', 1)[1].lower()
        filename = f"{str(uuid.uuid4())}.{file_extension}"
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        file.save(file_path)

        logger.info(f"File saved: {file_path}")
        log_document_operation('UPLOAD', file.filename, user_id)

        # Get file size and hash
        file_size = os.path.getsize(file_path)
        with open(file_path, 'rb') as f:
            content_hash = hashlib.sha256(f.read()).hexdigest()

        try:
            # Extract text from PDF
            text_content = extract_text_from_pdf(file_path)
            
            if not text_content.strip():
                logger.warning(f"No text extracted from PDF: {file.filename}")
                text_content = f"[PDF Document: {file.filename} - Text extraction failed or document contains only images]"

            chunks_created = 0
            
            # Only process embeddings if ChromaDB and embedding model are available
            if collection and embedding_model:
                try:
                    # Chunk the text
                    chunks = chunk_text(text_content)

                    # Generate embeddings and store in ChromaDB
                    logger.info(f"Generating embeddings for {len(chunks)} chunks")
                    embeddings = embedding_model.encode(chunks).tolist()

                    # Prepare metadata for each chunk
                    chunk_ids = [f"{filename}_{i}" for i in range(len(chunks))]
                    metadatas = [
                        {
                            "filename": file.filename, 
                            "chunk_id": i, 
                            "file_path": file_path, 
                            "user_id": user_id,
                            "upload_date": datetime.now(timezone.utc).isoformat()
                        } 
                        for i in range(len(chunks))
                    ]

                    # Add to ChromaDB
                    logger.info(f"Storing {len(chunks)} chunks in ChromaDB")
                    collection.add(
                        embeddings=embeddings,
                        documents=chunks,
                        metadatas=metadatas,
                        ids=chunk_ids
                    )
                    
                    chunks_created = len(chunks)
                    log_document_operation('CHROMADB_STORE', file.filename, user_id)
                    
                except Exception as embedding_error:
                    logger.error(f"Failed to create embeddings for {file.filename}: {embedding_error}")
                    # Continue without embeddings - document will still be stored
                    chunks_created = 0
            else:
                logger.warning("ChromaDB or embedding model not available - document uploaded without embeddings")

            # Get additional metadata from request
            document_type = request.form.get('document_type', 'general')
            related_policy = request.form.get('related_policy')
            related_claim = request.form.get('related_claim')

            # Create document record in JSON database
            document_data = {
                'filename': filename,
                'original_filename': file.filename,
                'file_path': file_path,
                'content_hash': content_hash,
                'uploaded_by': user_id,
                'file_size': file_size,
                'document_type': document_type,
                'related_policy': related_policy,
                'related_claim': related_claim,
                'metadata': {
                    'text_length': len(text_content),
                    'chunks_created': chunks_created,
                    'embedding_available': chunks_created > 0
                }
            }

            document = Document.create_document(document_data)
            
            logger.info(f"Document record created in database: ID {document['id']}")
            log_database_operation('INSERT', 'Document', record_id=document['id'], user_id=user_id)

            response_data = {
                'message': 'File uploaded and processed successfully',
                'document_id': document['id'],
                'filename': file.filename,
                'chunks_created': chunks_created,
                'text_extracted': len(text_content) > 0,
                'embedding_available': chunks_created > 0
            }

            logger.info(f"Document upload completed for user {user_id}: {file.filename}")

            return jsonify(response_data), 200

        except Exception as processing_error:
            # Clean up file if processing fails
            logger.error(f"Processing failed for {file.filename}: {processing_error}")
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Cleaned up file: {file_path}")
            log_document_operation('UPLOAD', file.filename, user_id, error=str(processing_error))
            return jsonify({'error': f'Error processing file: {str(processing_error)}'}), 500

    except Exception as e:
        logger.error(f"Document upload failed for user {user_id}, file {filename}: {e}")
        log_document_operation('UPLOAD', filename or 'unknown', user_id, error=str(e))
        return jsonify({'error': 'Document upload failed'}), 500


@document_bp.route('/query', methods=['POST'])
@jwt_required()
def query_documents():
    """Query documents using semantic search"""
    user_id = None
    query_text = None

    try:
        user_id = int(get_jwt_identity())
        data = request.get_json()
        query_text = data.get('query')
        n_results = data.get('n_results', 5)

        logger.info(f"Document query request from user {user_id}: {query_text}")

        if not query_text:
            logger.warning(f"Empty query from user {user_id}")
            return jsonify({'error': 'Query is required'}), 400

        # Check if ChromaDB and embedding are available
        if not collection or not embedding_model:
            return jsonify({
                'error': 'Document querying is not available. ChromaDB or embedding model not initialized.',
                'query': query_text,
                'results': [],
                'total_results': 0
            }), 503

        try:
            # Generate embedding for the query
            logger.info(f"Generating embedding for query: {query_text}")
            query_embedding = embedding_model.encode([query_text]).tolist()[0]

            # Search in ChromaDB with user filter
            logger.info("Searching ChromaDB for relevant chunks")
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where={"user_id": user_id}  # Filter by user
            )

            # Format results
            formatted_results = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    metadata = results['metadatas'][0][i] if results['metadatas'] else {}
                    distance = results['distances'][0][i] if results['distances'] else None
                    
                    formatted_results.append({
                        'content': doc,
                        'metadata': metadata,
                        'distance': distance,
                        'relevance_score': 1.0 - distance if distance is not None else None
                    })

            logger.info(f"Found {len(formatted_results)} relevant chunks for user {user_id}")
            log_document_operation('QUERY', query_text, user_id)
            
            response_data = {
                'query': query_text,
                'results': formatted_results,
                'total_results': len(formatted_results)
            }

            return jsonify(response_data), 200

        except Exception as query_error:
            logger.error(f"ChromaDB query failed for user {user_id}: {query_error}")
            log_document_operation('QUERY', query_text, user_id, error=str(query_error))
            return jsonify({'error': f'Error querying documents: {str(query_error)}'}), 500

    except Exception as e:
        logger.error(f"Document query failed for user {user_id}, query {query_text}: {e}")
        log_document_operation('QUERY', query_text or 'unknown', user_id, error=str(e))
        return jsonify({'error': 'Document query failed'}), 500


@document_bp.route('/list', methods=['GET'])
@jwt_required()
def list_documents():
    """List all documents uploaded by the current user"""
    user_id = None

    try:
        user_id = int(get_jwt_identity())
        logger.info(f"Document list request from user {user_id}")

        # Get all documents uploaded by the user
        documents = Document.get_all(filters={'uploaded_by': user_id})

        document_list = []
        for doc in documents:
            document_info = {
                'id': doc['id'],
                'filename': doc['original_filename'],
                'upload_date': doc['upload_date'],
                'file_size': doc['file_size'],
                'document_type': doc.get('document_type', 'general'),
                'related_policy': doc.get('related_policy'),
                'related_claim': doc.get('related_claim'),
                'metadata': doc.get('metadata', {})
            }
            document_list.append(document_info)

        # Sort by upload date (newest first)
        document_list.sort(key=lambda x: x['upload_date'], reverse=True)

        logger.info(f"Found {len(document_list)} documents for user {user_id}")
        log_database_operation('SELECT', 'Document', details=f"Found {len(document_list)} documents")
        
        response_data = {
            'documents': document_list,
            'total': len(document_list)
        }

        return jsonify(response_data), 200

    except Exception as e:
        logger.error(f"Document list failed for user {user_id}: {e}")
        log_database_operation('SELECT', 'Document', error=str(e))
        return jsonify({'error': 'Document list retrieval failed'}), 500


@document_bp.route('/<int:document_id>', methods=['DELETE'])
@jwt_required()
def delete_document(document_id):
    """Delete a document and its associated data"""
    user_id = None

    try:
        user_id = int(get_jwt_identity())
        logger.info(f"Document delete request from user {user_id} for document {document_id}")

        # Get the document
        document = Document.get_by_id(document_id)
        if not document:
            return jsonify({'error': 'Document not found'}), 404

        # Check if user owns the document
        if document['uploaded_by'] != user_id:
            logger.warning(f"User {user_id} attempted to delete document {document_id} not owned by them")
            return jsonify({'error': 'Access denied'}), 403

        try:
            # Delete file from filesystem
            file_path = document['file_path']
            if os.path.exists(file_path):
                os.remove(file_path)
                logger.info(f"Deleted file: {file_path}")

            # Delete chunks from ChromaDB if available
            if collection:
                try:
                    # Find and delete all chunks for this document
                    filename = document['filename']
                    chunk_results = collection.get(
                        where={"filename": document['original_filename']}
                    )
                    
                    if chunk_results['ids']:
                        collection.delete(ids=chunk_results['ids'])
                        logger.info(f"Deleted {len(chunk_results['ids'])} chunks from ChromaDB")
                        log_document_operation('CHROMADB_DELETE', document['original_filename'], user_id)
                        
                except Exception as chroma_error:
                    logger.error(f"Failed to delete chunks from ChromaDB: {chroma_error}")

            # Delete document record from database
            success = Document.delete(document_id)
            if not success:
                return jsonify({'error': 'Failed to delete document record'}), 500

            logger.info(f"Document {document_id} deleted successfully by user {user_id}")
            log_database_operation('DELETE', 'Document', record_id=document_id, user_id=user_id)

            return jsonify({
                'message': 'Document deleted successfully',
                'document_id': document_id
            }), 200

        except Exception as delete_error:
            logger.error(f"Error during document deletion: {delete_error}")
            return jsonify({'error': 'Error deleting document'}), 500

    except Exception as e:
        logger.error(f"Document delete failed for user {user_id}, document {document_id}: {e}")
        log_database_operation('DELETE', 'Document', record_id=document_id, error=str(e))
        return jsonify({'error': 'Document deletion failed'}), 500


@document_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_document_stats():
    """Get document statistics for the current user"""
    try:
        user_id = int(get_jwt_identity())
        logger.info(f"Document stats request from user {user_id}")

        # Get all documents for the user
        documents = Document.get_all(filters={'uploaded_by': user_id})
        
        # Calculate statistics
        total_documents = len(documents)
        total_size = sum(doc.get('file_size', 0) for doc in documents)
        
        # Count by document type
        type_counts = {}
        embedding_count = 0
        
        for doc in documents:
            doc_type = doc.get('document_type', 'general')
            type_counts[doc_type] = type_counts.get(doc_type, 0) + 1
            
            if doc.get('metadata', {}).get('embedding_available', False):
                embedding_count += 1

        stats = {
            'total_documents': total_documents,
            'total_size_bytes': total_size,
            'total_size_mb': round(total_size / (1024 * 1024), 2),
            'documents_with_embeddings': embedding_count,
            'documents_by_type': type_counts,
            'chromadb_available': collection is not None,
            'embedding_model_available': embedding_model is not None
        }

        return jsonify(stats), 200

    except Exception as e:
        logger.error(f"Document stats failed: {e}")
        return jsonify({'error': 'Failed to retrieve document statistics'}), 500
