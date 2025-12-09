# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Top level agent for data agent multi-agents.

-- it get data from database (e.g., BQ) using NL2SQL
-- then, it use NL2Py to do further data analysis as needed
"""

from google.adk.tools import ToolContext
from google.adk.tools.agent_tool import AgentTool

from .sub_agents import ds_agent, db_agent
from .utils.logging_bq import log_event
import os
import time


async def call_db_agent(
    question: str,
    tool_context: ToolContext,
):
    """Tool to call database (nl2sql) agent."""
    print(
        "\n call_db_agent.use_database:"
        f' {tool_context.state["all_db_settings"]["use_database"]}'
    )

    agent_tool = AgentTool(agent=db_agent)

    # Log incoming tool call
    log_event(
        tool_context.state,
        event="tool_call",
        agent="root",
        tool="db_agent",
        user_input=question,
        user_message=question,
        model=os.getenv("BIGQUERY_AGENT_MODEL"),
    )
    start = time.perf_counter()
    db_agent_output = await agent_tool.run_async(
        args={"request": question}, tool_context=tool_context
    )
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    tool_context.state["db_agent_output"] = db_agent_output
    # Log tool result
    log_event(
        tool_context.state,
        event="tool_result",
        agent="db_agent",
        tool="db_agent",
        response=str(db_agent_output)[:8000],
        model=os.getenv("BIGQUERY_AGENT_MODEL"),
        latency_ms=elapsed_ms,
    )
    return db_agent_output


async def call_ds_agent(
    question: str,
    tool_context: ToolContext,
):
    """Tool to call data science (nl2py) agent."""

    if question == "N/A":
        return tool_context.state["db_agent_output"]

    input_data = tool_context.state["query_result"]

    question_with_data = f"""
  Question to answer: {question}

  Actual data to analyze prevoius quesiton is already in the following:
  {input_data}

  """

    agent_tool = AgentTool(agent=ds_agent)

    # Log incoming tool call
    log_event(
        tool_context.state,
        event="tool_call",
        agent="root",
        tool="ds_agent",
        user_input=question,
        user_message=question,
        model=os.getenv("ANALYTICS_AGENT_MODEL"),
    )

    start = time.perf_counter()
    ds_agent_output = await agent_tool.run_async(
        args={"request": question_with_data}, tool_context=tool_context
    )
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    tool_context.state["ds_agent_output"] = ds_agent_output
    # Log tool result
    log_event(
        tool_context.state,
        event="tool_result",
        agent="ds_agent",
        tool="ds_agent",
        response=str(ds_agent_output)[:8000],
        model=os.getenv("ANALYTICS_AGENT_MODEL"),
        latency_ms=elapsed_ms,
    )
    return ds_agent_output
