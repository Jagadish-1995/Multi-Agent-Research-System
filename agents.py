from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from tools import web_search, scrape_url
from llm_factory import get_llm, get_available_models

#1st Agent Setup: Search Agent
def build_search_agent(model_name=None):
    if model_name is None:
        model_name = get_available_models()[0]

    llm = get_llm(model_name)

    return create_agent(
        model=llm,
        tools=[web_search]
    )


#2nd Agent Setup: Reader Agent
def build_reader_agent(model_name=None):
    if model_name is None:
        model_name = get_available_models()[0]

    llm = get_llm(model_name)

    return create_agent(
        model=llm,
        tools=[scrape_url]
    )

#Writer Prompt
writer_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are an expert research writer. "
        "Write clear, Structured and insightful reports. "

    ),
    (
        "human",
        """Write a detailed research report on the topic below.
        
        Topic: {topic}

        Research Gathered: {research}

        Structure the report as:
        -Introduction
        -Key Findings (Minimum 3 well-explained points)
        -Conclusion
        -Sources (list all URLs found in the research)

        Be detailed, factual and professional. """
    )
])

#Writer Chain Factory
def build_writer_chain(model_name=None):
    if model_name is None:
        model_name = get_available_models()[0]

    llm = get_llm(model_name)

    return writer_prompt | llm | StrOutputParser()

#Critic Prompt
critic_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        "You are a sharp and constructive research critic. "
        "Be honest and specific. "
    ),
    (
        "human",
        """Review the research report below and evaluate it strictly.
        
        Report: {report}
        
        Respond in this exact format:
        
        Score: X/10
        
        Strengths:
        - ...
        - ...
        
        Area of Improvement:
        - ...
        - ...
        
        One line verdict:
        ...."""
    )
])

# Critic Chain Factory
def build_critic_chain(model_name=None):
    if model_name is None:
        model_name = get_available_models()[0]

    llm = get_llm(model_name)

    return critic_prompt | llm | StrOutputParser()

# Backward compatibility with existing imports
writer_chain = build_writer_chain()
critic_chain = build_critic_chain()

