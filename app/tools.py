"""
LangChain Tools for InsuraGenie
Agent tools for policy, claim, and customer operations using JSON database
"""

from langchain.tools import tool
from app.models import User, Policy, Claim
from app.logging_config import log_database_operation
from datetime import datetime, timezone
import logging
import random
import secrets

logger = logging.getLogger('insuragenie.tools')


@tool
def get_policy_info(customer_id) -> dict:
    """
    Retrieves all policy information for a specific customer.
    
    This tool retrieves comprehensive policy information for a given customer ID,
    including all active and inactive policies with full details.
    
    Args:
        customer_id: The customer ID to look up policies for (can be int or string)
    
    Returns:
        dict: Customer details, total policy count, and array of policy objects with full details 
        including policy_id, type, coverage, premiums, dates, and type-specific information 
        (vehicle_info for Auto, property_info for Home/Renters, beneficiaries for Life, network for Health)
    """
    try:
        # Handle case where LangChain passes 'customer_id=456' as a string or just 'customer_id'
        if isinstance(customer_id, str):
            # If it's just 'customer_id' without a value, return clear error
            if customer_id.lower() in ['customer_id', 'none', 'null', '']:
                return {"error": "No customer ID provided. Please provide an actual customer ID number (e.g., 1, 2, 3)."}
            
            # Handle 'customer_id=456' format
            if '=' in customer_id:
                if customer_id.startswith('customer_id='):
                    customer_id = customer_id.replace('customer_id=', '').strip('"')
                else:
                    # Handle other potential formats
                    customer_id = customer_id.split('=')[-1].strip('"')
        
        # Convert customer_id to int if it's a string
        customer_id = int(customer_id)
        
        logger.info(f"Getting policy info for customer_id: {customer_id}")
        
        # Verify customer exists
        customer = User.get_by_id(customer_id)
        if not customer:
            logger.warning(f"Customer not found: {customer_id}")
            return {"error": f"Customer ID {customer_id} not found"}
        
        # Get all policies for the customer
        policies = Policy.get_policies_by_customer(customer_id)
        
        if not policies:
            logger.warning(f"No policies found for customer_id: {customer_id}")
            log_database_operation('SELECT', 'Policy')
            return {"message": f"No policies found for customer {customer['username']} (ID: {customer_id})"}
        
        policy_list = []
        for policy in policies:
            policy_info = {
                'policy_id': policy['policy_id'],
                'customer_id': policy['customer_id'],
                'customer_name': policy['customer_name'],
                'policy_type': policy['policy_type'],
                'coverage_amount': policy['coverage_amount'],
                'premium': policy['premium'],
                'start_date': policy['start_date'],
                'end_date': policy['end_date'],
                'status': policy['status'],
                'deductible': policy.get('deductible', 0)
            }
            
            # Add type-specific information
            if policy['policy_type'] == 'Auto' and 'vehicle_info' in policy:
                policy_info['vehicle_info'] = policy['vehicle_info']
            elif policy['policy_type'] == 'Home' and 'property_info' in policy:
                policy_info['property_info'] = policy['property_info']
            elif policy['policy_type'] == 'Life' and 'beneficiaries' in policy:
                policy_info['beneficiaries'] = policy['beneficiaries']
            elif policy['policy_type'] == 'Health' and 'network' in policy:
                policy_info['network'] = policy['network']
            elif policy['policy_type'] == 'Renters' and 'property_info' in policy:
                policy_info['property_info'] = policy['property_info']
            
            policy_list.append(policy_info)
        
        logger.info(f"Retrieved {len(policies)} policies for customer_id: {customer_id}")
        log_database_operation('SELECT', 'Policy')
        
        return {
            'customer_id': customer_id,
            'customer_name': customer['username'],
            'total_policies': len(policy_list),
            'policies': policy_list
        }
        
    except ValueError:
        logger.error(f"Invalid customer_id format: {customer_id}")
        return {"error": "Invalid customer ID format"}
    except Exception as e:
        logger.error(f"Error getting policy info for customer_id {customer_id}: {e}")
        log_database_operation('SELECT', 'Policy', error=str(e))
        return {"error": f"Error retrieving policy information: {str(e)}"}


@tool
def get_policy_by_id(policy_id) -> dict:
    """
    Retrieves detailed information for a specific policy by policy ID.
    
    This tool provides complete policy details for a specific policy ID,
    including customer information, coverage details, and related claims count.
    
    Args:
        policy_id: The policy ID to look up (can be string)
    
    Returns:
        dict: Complete policy details including customer info, coverage details, dates, status, 
        type-specific information (vehicle_info, property_info, beneficiaries, network), 
        and related claims count
    """
    try:
        # Handle case where LangChain passes 'policy_id=POL123' as a string
        if isinstance(policy_id, str) and '=' in policy_id:
            # Extract the actual policy ID from 'policy_id=POL123' format
            if policy_id.startswith('policy_id='):
                policy_id = policy_id.replace('policy_id=', '')
            else:
                # Handle other potential formats
                policy_id = policy_id.split('=')[-1]
        
        logger.info(f"Getting policy by ID: {policy_id}")
        
        policy = Policy.get_by_policy_id(policy_id)
        
        if not policy:
            logger.warning(f"Policy not found: {policy_id}")
            log_database_operation('SELECT', 'Policy')
            return {"error": f"Policy {policy_id} not found"}
        
        logger.info(f"Retrieved policy: {policy_id}")
        log_database_operation('SELECT', 'Policy', record_id=policy['policy_id'])
        
        policy_details = {
            'policy_id': policy['policy_id'],
            'customer_id': policy['customer_id'],
            'customer_name': policy['customer_name'],
            'policy_type': policy['policy_type'],
            'coverage_amount': policy['coverage_amount'],
            'premium': policy['premium'],
            'start_date': policy['start_date'],
            'end_date': policy['end_date'],
            'status': policy['status'],
            'deductible': policy.get('deductible', 0),
            'created_at': policy['created_at'],
            'updated_at': policy['updated_at']
        }
        
        # Add type-specific information
        if policy['policy_type'] == 'Auto' and 'vehicle_info' in policy:
            policy_details['vehicle_info'] = policy['vehicle_info']
        elif policy['policy_type'] == 'Home' and 'property_info' in policy:
            policy_details['property_info'] = policy['property_info']
        elif policy['policy_type'] == 'Life' and 'beneficiaries' in policy:
            policy_details['beneficiaries'] = policy['beneficiaries']
        elif policy['policy_type'] == 'Health' and 'network' in policy:
            policy_details['network'] = policy['network']
        elif policy['policy_type'] == 'Renters' and 'property_info' in policy:
            policy_details['property_info'] = policy['property_info']
        
        # Get related claims
        related_claims = Claim.get_claims_by_policy(policy_id)
        policy_details['related_claims_count'] = len(related_claims)
        
        return policy_details
        
    except Exception as e:
        logger.error(f"Error getting policy by ID {policy_id}: {e}")
        log_database_operation('SELECT', 'Policy', error=str(e))
        return {"error": f"Error retrieving policy: {str(e)}"}


@tool
def submit_claim(policy_id, customer_id, claim_type, description, amount_claimed) -> dict:
    """
    Submits a new insurance claim with validation and generates claim ID.
    
    This tool validates customer and policy information, checks policy status,
    creates a new claim with a unique claim ID, and provides next steps.
    
    ALL PARAMETERS ARE REQUIRED - do not call this tool unless you have 
    actual values from the user for all parameters.
    
    Args:
        policy_id: The policy ID for the claim (e.g., "POL001")
        customer_id: The customer ID filing the claim (e.g., 1)
        claim_type: Type of claim (e.g., "Collision", "Theft", "Fire")
        description: Description of the incident (detailed text)
        amount_claimed: The amount being claimed (e.g., 2500.0)
    
    Returns:
        dict: Submission status, generated claim_id, customer details, claim information, 
        and next steps instructions for the customer
    """
    try:
        # Validate that all required parameters have actual values (not placeholders or None)
        if not policy_id or str(policy_id).lower() in ['policy_id', 'none', 'null', '']:
            return {"error": "Policy ID is required. Please provide your actual policy ID (e.g., POL001)."}
        
        if not customer_id or str(customer_id).lower() in ['customer_id', 'none', 'null', '']:
            return {"error": "Customer ID is required. Please provide your customer ID number."}
            
        if not claim_type or str(claim_type).lower() in ['claim_type', 'none', 'null', '']:
            return {"error": "Claim type is required. Please specify what type of claim this is (e.g., Collision, Theft, Fire)."}
            
        if not description or str(description).lower() in ['description', 'none', 'null', '']:
            return {"error": "Description is required. Please provide details about what happened."}
            
        if not amount_claimed or str(amount_claimed).lower() in ['amount_claimed', 'none', 'null', '']:
            return {"error": "Amount claimed is required. Please specify how much you are claiming."}
        # Handle case where LangChain passes all parameters as comma-separated string in policy_id
        if isinstance(policy_id, str) and ',' in policy_id and customer_id is None:
            # Split the comma-separated string
            parts = [part.strip() for part in policy_id.split(',')]
            if len(parts) >= 5:
                policy_id = parts[0]
                customer_id = parts[1]
                claim_type = parts[2]
                # Description might contain commas, so join the middle parts
                description = ', '.join(parts[3:-1])
                amount_claimed = parts[-1]
        
        # Handle LangChain parameter parsing issues for individual parameters
        def clean_param(param, param_name):
            if isinstance(param, str) and '=' in param:
                if param.startswith(f'{param_name}='):
                    return param.replace(f'{param_name}=', '')
                else:
                    return param.split('=')[-1]
            return param
        
        policy_id = clean_param(policy_id, 'policy_id')
        customer_id = clean_param(customer_id, 'customer_id')
        claim_type = clean_param(claim_type, 'claim_type')
        description = clean_param(description, 'description')
        amount_claimed = clean_param(amount_claimed, 'amount_claimed')
        
        # Convert inputs to proper types
        customer_id = int(customer_id)
        amount_claimed = float(amount_claimed)
        
        logger.info(f"Submitting claim for policy_id: {policy_id}, customer_id: {customer_id}")
        
        # Verify customer exists
        customer = User.get_by_id(customer_id)
        if not customer:
            logger.warning(f"Customer not found: {customer_id}")
            return {"error": f"Customer ID {customer_id} not found"}
        
        # Verify policy exists and belongs to customer
        policy = Policy.get_by_policy_id(policy_id)
        if not policy:
            logger.warning(f"Policy not found: {policy_id}")
            return {"error": f"Policy {policy_id} not found"}
        
        if policy['customer_id'] != customer_id:
            logger.warning(f"Policy {policy_id} does not belong to customer {customer_id}")
            return {"error": f"Policy {policy_id} not found for customer {customer_id}"}
        
        # Check if policy is active
        if policy['status'] != 'Active':
            logger.warning(f"Policy {policy_id} is not active: {policy['status']}")
            return {"error": f"Policy {policy_id} is not active (status: {policy['status']})"}
        
        # Generate unique claim ID
        claim_id = f"CLM{random.randint(1000, 9999)}"
        
        # Ensure claim ID is unique
        existing_claim = Claim.get_by_claim_id(claim_id)
        while existing_claim:
            claim_id = f"CLM{random.randint(1000, 9999)}"
            existing_claim = Claim.get_by_claim_id(claim_id)
        
        try:
            # Create new claim
            claim_data = {
                'claim_id': claim_id,
                'policy_id': policy_id,
                'customer_id': customer_id,
                'claim_type': claim_type,
                'description': description,
                'amount_claimed': amount_claimed,
                'status': 'Pending',
                'incident_details': {
                    'date_of_incident': datetime.now(timezone.utc).isoformat(),
                    'submitted_via': 'AI Assistant'
                }
            }
            
            new_claim = Claim.create_claim(claim_data)
            
            logger.info(f"Claim submitted successfully: {claim_id}")
            log_database_operation('INSERT', 'Claim', record_id=claim_id)
            
            return {
                'status': 'success',
                'message': 'Claim submitted successfully',
                'claim_id': claim_id,
                'policy_id': policy_id,
                'customer_id': customer_id,
                'customer_name': policy['customer_name'],
                'claim_type': claim_type,
                'amount_claimed': amount_claimed,
                'claim_status': 'Pending',
                'date_filed': new_claim['date_filed'],
                'next_steps': 'Your claim has been submitted and assigned ID ' + claim_id + '. You will receive updates on the processing status within 24-48 hours.'
            }
            
        except Exception as db_error:
            logger.error(f"Database error submitting claim: {db_error}")
            log_database_operation('INSERT', 'Claim', error=str(db_error))
            return {"error": f"Failed to submit claim: Database error"}
            
    except ValueError as ve:
        logger.error(f"Invalid input format for claim submission: {ve}")
        return {"error": "Invalid input format. Please check customer ID and amount claimed."}
    except Exception as e:
        logger.error(f"Error submitting claim for policy_id {policy_id}: {e}")
        log_database_operation('INSERT', 'Claim', error=str(e))
        return {"error": f"Error submitting claim: {str(e)}"}


@tool
def get_claim_status(claim_id) -> dict:
    """
    Retrieves current status and details of a specific claim.
    
    This tool provides comprehensive claim information including current status,
    financial details, processing dates, adjuster information, and status explanations.
    
    Args:
        claim_id: The claim ID to look up (can be string)
    
    Returns:
        dict: Claim details, status, amounts (claimed/approved), dates (filed/processed), 
        adjuster info, incident details, policy context, and human-readable status explanation
    """
    try:
        # Handle case where LangChain passes 'claim_id=CLM123' as a string
        if isinstance(claim_id, str) and '=' in claim_id:
            # Extract the actual claim ID from 'claim_id=CLM123' format
            if claim_id.startswith('claim_id='):
                claim_id = claim_id.replace('claim_id=', '')
            else:
                # Handle other potential formats
                claim_id = claim_id.split('=')[-1]
        
        logger.info(f"Getting claim status for: {claim_id}")
        
        claim = Claim.get_by_claim_id(claim_id)
        
        if not claim:
            logger.warning(f"Claim not found: {claim_id}")
            log_database_operation('SELECT', 'Claim')
            return {"error": f"Claim {claim_id} not found"}
        
        logger.info(f"Retrieved claim status: {claim_id}")
        log_database_operation('SELECT', 'Claim', record_id=claim_id)
        
        # Get related policy for additional context
        policy = Policy.get_by_policy_id(claim['policy_id'])
        
        claim_info = {
            'claim_id': claim['claim_id'],
            'policy_id': claim['policy_id'],
            'customer_id': claim['customer_id'],
            'claim_type': claim['claim_type'],
            'description': claim['description'],
            'amount_claimed': claim['amount_claimed'],
            'amount_approved': claim.get('amount_approved'),
            'status': claim['status'],
            'date_filed': claim['date_filed'],
            'date_processed': claim.get('date_processed'),
            'adjuster': claim.get('adjuster'),
            'created_at': claim['created_at'],
            'updated_at': claim['updated_at']
        }
        
        # Add incident details if available
        if 'incident_details' in claim:
            claim_info['incident_details'] = claim['incident_details']
        
        # Add policy context
        if policy:
            claim_info['policy_type'] = policy['policy_type']
            claim_info['policy_status'] = policy['status']
        
        # Add status explanation
        status_explanations = {
            'Pending': 'Your claim is being reviewed. Initial assessment is in progress.',
            'Under Review': 'Your claim is being thoroughly investigated by our claims team.',
            'Investigating': 'Additional investigation is required. We may contact you for more information.',
            'Approved': 'Your claim has been approved and payment processing is being arranged.',
            'Paid': 'Your claim has been processed and payment has been issued.',
            'Rejected': 'Your claim has been denied. Please contact customer service for details.',
            'Closed': 'Your claim has been resolved and closed.'
        }
        
        claim_info['status_explanation'] = status_explanations.get(claim['status'], 'Status unknown')
        
        return claim_info
        
    except Exception as e:
        logger.error(f"Error getting claim status for {claim_id}: {e}")
        log_database_operation('SELECT', 'Claim', error=str(e))
        return {"error": f"Error retrieving claim status: {str(e)}"}


@tool
def get_customer_claims(customer_id) -> dict:
    """
    Retrieves all claims history for a specific customer with summary statistics.
    
    This tool provides complete claims history for a customer including financial summaries,
    status breakdowns, and chronologically sorted claim details.
    
    Args:
        customer_id: The customer ID to look up claims for (can be int or string)
    
    Returns:
        dict: Customer info, total claims count, financial summaries (total claimed/approved), 
        status breakdown by claim status, and chronologically sorted array of all customer claims
    """
    try:
        # Handle case where LangChain passes 'customer_id=456' as a string
        if isinstance(customer_id, str) and '=' in customer_id:
            # Extract the actual customer ID from 'customer_id=456' format
            if customer_id.startswith('customer_id='):
                customer_id = customer_id.replace('customer_id=', '')
            else:
                # Handle other potential formats
                customer_id = customer_id.split('=')[-1]
        
        # Convert customer_id to int if it's a string
        customer_id = int(customer_id)
        
        logger.info(f"Getting all claims for customer_id: {customer_id}")
        
        # Verify customer exists
        customer = User.get_by_id(customer_id)
        if not customer:
            logger.warning(f"Customer not found: {customer_id}")
            return {"error": f"Customer ID {customer_id} not found"}
        
        claims = Claim.get_claims_by_customer(customer_id)
        
        if not claims:
            logger.info(f"No claims found for customer_id: {customer_id}")
            log_database_operation('SELECT', 'Claim')
            return {"message": f"No claims found for customer {customer['username']} (ID: {customer_id})"}
        
        claim_list = []
        for claim in claims:
            claim_info = {
                'claim_id': claim['claim_id'],
                'policy_id': claim['policy_id'],
                'claim_type': claim['claim_type'],
                'description': claim['description'],
                'amount_claimed': claim['amount_claimed'],
                'amount_approved': claim.get('amount_approved'),
                'status': claim['status'],
                'date_filed': claim['date_filed'],
                'date_processed': claim.get('date_processed'),
                'adjuster': claim.get('adjuster')
            }
            
            # Add incident details if available (abbreviated for list view)
            if 'incident_details' in claim and 'date_of_incident' in claim['incident_details']:
                claim_info['date_of_incident'] = claim['incident_details']['date_of_incident']
            
            claim_list.append(claim_info)
        
        # Sort claims by date filed (newest first)
        claim_list.sort(key=lambda x: x['date_filed'], reverse=True)
        
        # Calculate summary statistics
        total_claimed = sum(claim['amount_claimed'] for claim in claims)
        total_approved = sum(claim.get('amount_approved', 0) for claim in claims if claim.get('amount_approved'))
        
        status_counts = {}
        for claim in claims:
            status = claim['status']
            status_counts[status] = status_counts.get(status, 0) + 1
        
        logger.info(f"Retrieved {len(claims)} claims for customer_id: {customer_id}")
        log_database_operation('SELECT', 'Claim')
        
        return {
            'customer_id': customer_id,
            'customer_name': customer['username'],
            'total_claims': len(claim_list),
            'total_amount_claimed': total_claimed,
            'total_amount_approved': total_approved,
            'claims_by_status': status_counts,
            'claims': claim_list
        }
        
    except ValueError:
        logger.error(f"Invalid customer_id format: {customer_id}")
        return {"error": "Invalid customer ID format"}
    except Exception as e:
        logger.error(f"Error getting claims for customer_id {customer_id}: {e}")
        log_database_operation('SELECT', 'Claim', error=str(e))
        return {"error": f"Error retrieving claims: {str(e)}"}


@tool
def get_customer_info(customer_id) -> dict:
    """
    Retrieves customer profile information with account summary.
    
    This tool provides comprehensive customer information including profile data,
    contact details, account status, and summary statistics of their policies and claims.
    
    Args:
        customer_id: The customer ID to look up (can be int or string)
    
    Returns:
        dict: Customer profile data (username, email, profile details), contact information, 
        account status, creation date, and summary statistics of total/active policies and pending claims
    """
    try:
        # Handle case where LangChain passes 'customer_id=456' as a string
        if isinstance(customer_id, str) and '=' in customer_id:
            # Extract the actual customer ID from 'customer_id=456' format
            if customer_id.startswith('customer_id='):
                customer_id = customer_id.replace('customer_id=', '')
            else:
                # Handle other potential formats
                customer_id = customer_id.split('=')[-1]
        
        customer_id = int(customer_id)
        
        logger.info(f"Getting customer info for customer_id: {customer_id}")
        
        customer = User.get_by_id(customer_id)
        if not customer:
            logger.warning(f"Customer not found: {customer_id}")
            return {"error": f"Customer ID {customer_id} not found"}
        
        # Get customer policies and claims for summary
        policies = Policy.get_policies_by_customer(customer_id)
        claims = Claim.get_claims_by_customer(customer_id)
        
        customer_info = {
            'customer_id': customer['id'],
            'username': customer['username'],
            'email': customer['email'],
            'is_active': customer['is_active'],
            'created_at': customer['created_at'],
            'profile': customer.get('profile', {}),
            'summary': {
                'total_policies': len(policies),
                'active_policies': len([p for p in policies if p['status'] == 'Active']),
                'total_claims': len(claims),
                'pending_claims': len([c for c in claims if c['status'] == 'Pending'])
            }
        }
        
        logger.info(f"Retrieved customer info for customer_id: {customer_id}")
        log_database_operation('SELECT', 'User')
        
        return customer_info
        
    except ValueError:
        logger.error(f"Invalid customer_id format: {customer_id}")
        return {"error": "Invalid customer ID format"}
    except Exception as e:
        logger.error(f"Error getting customer info for customer_id {customer_id}: {e}")
        log_database_operation('SELECT', 'User', error=str(e))
        return {"error": f"Error retrieving customer information: {str(e)}"}

