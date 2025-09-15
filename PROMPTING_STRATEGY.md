# LangChain Prompt Strategy for InsuraGenie

## Overview
InsuraGenie uses a sophisticated **ReAct (Reasoning + Acting) prompt strategy** with LangChain to create an intelligent insurance assistant that combines reasoning with tool-based actions.

## Core Prompt Architecture

### 1. **Dual-Level Query Processing**
```
User Query → Classification → Route Decision
                ↓
    ┌─────────────────┬─────────────────┐
    │   TOOLS_NEEDED  │ DIRECT_RESPONSE │
    │   (Use ReAct)   │   (LLM Only)    │
    └─────────────────┴─────────────────┘
```

**Classification Prompt:**
- Determines if query needs database tools or just information
- Routes "check policy POL001" → Tools
- Routes "how to file a claim" → Direct response

### 2. **ReAct Agent Prompt Template**

**Structure:**
```
Role Definition → Sample Data → Behavior Guidelines → ReAct Format
```

**Key Components:**
- **Role**: "You are a helpful insurance assistant"
- **Tools**: 6 insurance-specific functions (policies, claims, customers)
- **Sample Data**: JSON examples of policies, claims, documents
- **Constraints**: Never use placeholders, always ask for real data

### 3. **Critical Behavioral Instructions**

**For Claim Filing:**
```
❌ DON'T: Try to fetch user info with tools
✅ DO: Ask directly for Policy ID, Customer ID, Claim Type, etc.
```

**For Information Lookup:**
```
❌ DON'T: Use placeholder values like "customer_id"
✅ DO: Only use tools when user provides specific IDs
```

### 4. **ReAct Format Enforcement**
```
Question: {user_input}
Thought: [reasoning about what to do]
Action: [tool_name] or [direct_response]
Action Input: [actual_values_only]
Observation: [tool_result]
Final Answer: [user-friendly_response]
```

## Strategic Benefits

### **Prevents Common AI Failures**
- **No Hallucinated Data**: Never invents policy IDs or customer info
- **No Placeholder Usage**: Blocks "customer_id" style tool calls
- **Guided Information Gathering**: Forces proper claim filing process

### **Insurance Domain Optimization**
- **Sample Data Context**: Agent understands insurance data structures
- **Workflow-Aware**: Knows when to use tools vs. provide guidance  
- **Error Prevention**: Multiple validation layers prevent bad tool calls

### **Performance Features**
- **Smart Routing**: Saves API calls by avoiding unnecessary tool usage
- **Context Retention**: Session-based conversation memory
- **Fallback Handling**: Graceful degradation when tools fail

## Example Flow

**User:** "I want to file a claim"
**Classification:** DIRECT_RESPONSE (needs more info)
**Agent Response:** 
```
"To file your claim, I need:
1) Policy ID (like POL001)
2) Customer ID  
3) Claim type (e.g., 'Collision')
4) Description of incident
5) Amount you're claiming"
```

**User:** "Policy POL001, Customer 123, Collision, car damage, $2500"  
**Classification:** TOOLS_NEEDED (has all required data)
**Agent:** Uses `submit_claim` tool with real values
**Result:** Claim successfully submitted with ID CLM456

## Technical Implementation

- **LangChain Framework**: ReAct agent with custom prompt template
- **LLM**: Groq API (llama-3.1-8b-instant) with temperature=0
- **Tools**: 6 custom insurance functions with validation
- **Error Handling**: Max 3 iterations, 60-second timeout
- **Logging**: Comprehensive tracking of agent decisions and performance

This prompt strategy creates a reliable, domain-specific AI assistant that behaves predictably while maintaining natural conversation flow.
