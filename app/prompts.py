sample_data = """ \
Sample Policy strucutre: {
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
  "vehicle_info": {
    "make": "Toyota",
    "model": "Camry",
    "year": 2020,
    "vin": "1HGBH41JXMN109186",
    "license_plate": "ABC-1234"
  },
  "created_at": "2023-01-15T08:30:00Z",
  "updated_at": "2023-01-15T08:30:00Z"
}

Sample Claim structure: {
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
  "incident_details": {
    "date_of_incident": "2023-08-10T17:45:00Z",
    "location": "Main St & Oak Ave intersection",
    "weather_conditions": "Clear",
    "police_report": "PR-2023-081001",
    "witnesses": [
      "Emily Davis",
      "Michael Chen"
    ]
  },
  "created_at": "2023-08-15T14:30:00Z",
  "updated_at": "2023-08-22T10:15:00Z"
}

Sample document structure: {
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
  "metadata": {
    "pages": 12,
    "language": "en",
    "version": "2023.1"
  }
}
"""
