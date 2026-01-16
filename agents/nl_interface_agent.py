from agents.llm_wrapper import get_llm, DEFAULT_MODEL
from agents.tools import SQLPlan, AGENT_TOOLS
from langchain_core.prompts import ChatPromptTemplate
from langgraph.prebuilt import create_react_agent
import json
import re

class NaturalLanguageAgent:
    def __init__(self):
        self.llm = get_llm(DEFAULT_MODEL, 0.0)
        self.agent = create_react_agent(self.llm, AGENT_TOOLS)

    def interpret(self, user_input: str, schema_hint: str) -> dict:
        messages = [("user", f"""You are a database expert.
Use your tools to investigate the schema and validate safety.
User Request: {user_input}

1. Call get_schema() to see tables
2. Call check_pii() on interesting columns
3. Call validate_sql() on your proposed query

After using tools, Output the FINAL JSON directly:
{{
  "intent": "...",
  "action": "...",
  "sql": "..."
}}
""")]
        
        result = self.agent.invoke({"messages": messages})
        final_content = result["messages"][-1].content

        try:
            match = re.search(r'\{.*\}', final_content, re.DOTALL)
            if match:
                json_str = match.group(0)
                plan = json.loads(json_str)
                return {
                    "intent": plan.get("intent", "Execute query"),
                    "action": plan.get("action", "Run SQL"),
                    "sql": plan.get("sql", "")
                }
        except Exception:
            pass

        prompt = ChatPromptTemplate.from_messages([
            ("system", "Extract the SQL plan from this text into JSON."),
            ("human", f"Text: {final_content}\n\nSchema: {schema_hint}")
        ])
        chain = prompt | self.llm.with_structured_output(SQLPlan)
        fallback = chain.invoke({})
        
        return {
            "intent": fallback.intent,
            "action": fallback.action,
            "sql": fallback.sql
        }