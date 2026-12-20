
from agents import (
    build_search_agent,
    build_reader_agent,
    build_writer_chain,
    build_critic_chain
)

from llm_factory import get_available_models
from groq import APIStatusError, RateLimitError


# ==========================================================
# 1. CHECK WHETHER THE ERROR SUPPORTS MODEL FALLBACK
# ==========================================================

def is_fallback_error(error):
    """
    Identify errors for which trying another model may help.
    """

    # Groq rate-limit exception
    if isinstance(error, RateLimitError):
        return True

    # Other Groq API errors
    if isinstance(error, APIStatusError):

        if error.status_code in (413, 429, 503):
            return True

    error_message = str(error).lower()

    keywords = [
        "rate_limit_exceeded",
        "rate limit",
        "tokens per minute",
        "input tokens per minute",
        "output tokens per minute",
        "quota exceeded",
        "too many requests",
        "service unavailable"
    ]

    return any(keyword in error_message for keyword in keywords)


# ==========================================================
# 2. AUTOMATIC MODEL FALLBACK FUNCTION
# ==========================================================

def invoke_with_fallback(stage_name, invoke_function):

    models = get_available_models()
    last_error = None

    for index, model_name in enumerate(models):

        print(
            f"\n[{stage_name}] Trying model: {model_name}",
            flush=True
        )

        try:

            result = invoke_function(model_name)

            print(
                f"[{stage_name}] Success with model: {model_name}",
                flush=True
            )

            return result

        except Exception as error:

            last_error = error

            print(
                f"\n[{stage_name}] Failed with model: {model_name}",
                flush=True
            )

            print(
                f"Reason: {error}",
                flush=True
            )

            # Stop for errors that fallback cannot solve
            if not is_fallback_error(error):
                raise

            # Move to the next model
            if index < len(models) - 1:

                next_model = models[index + 1]

                print(
                    f"\n[{stage_name}] Switching to next model: "
                    f"{next_model}",
                    flush=True
                )

            else:

                print(
                    f"\n[{stage_name}] All configured models "
                    f"have reached their limits or failed.",
                    flush=True
                )

    # IMPORTANT:
    # This must remain OUTSIDE the for loop.
    raise RuntimeError(
        f"{stage_name} failed with all configured models. "
        f"Please try again later. Last error: {last_error}"
    ) from last_error


# ==========================================================
# 3. MAIN RESEARCH PIPELINE
# ==========================================================

def run_research_pipeline(topic: str) -> dict:

    state = {}

    # ------------------------------------------------------
    # STEP 1: SEARCH AGENT
    # ------------------------------------------------------

    print("\n", "=" * 50)
    print("Step 1: Search Agent Working")
    print("=" * 50, "\n")

    def run_search(model_name):

        search_agent = build_search_agent(model_name)

        return search_agent.invoke({
            "messages": [
                (
                    "user",
                    f"Find recent, reliable and detailed information "
                    f"about {topic}"
                )
            ]
        })

    search_results = invoke_with_fallback(
        "Search Agent",
        run_search
    )

    state["search_results"] = (
        search_results["messages"][-1].content
    )

    print("\nSearch results:\n", state["search_results"])


    # ------------------------------------------------------
    # STEP 2: READER AGENT
    # ------------------------------------------------------

    print("\n", "=" * 50)
    print("Step 2: Reader Agent Working")
    print("=" * 50, "\n")

    def run_reader(model_name):

        reader_agent = build_reader_agent(model_name)

        return reader_agent.invoke({
            "messages": [
                (
                    "user",
                    f"Based on the following search result about {topic}, "
                    f"pick the most relevant URL and scrape it for "
                    f"deeper content.\n\n"
                    f"Search Results:\n"
                    f"{state['search_results'][:800]}"
                )
            ]
        })

    reader_result = invoke_with_fallback(
        "Reader Agent",
        run_reader
    )

    state["scraped_content"] = (
        reader_result["messages"][-1].content
    )

    print("\nScraped content:\n", state["scraped_content"])


    # ------------------------------------------------------
    # STEP 3: WRITER CHAIN
    # ------------------------------------------------------

    print("\n", "=" * 50)
    print("Step 3: Writer Agent Working")
    print("=" * 50, "\n")

    research_combined = (
        f"Search Results:\n\n"
        f"{state['search_results'][:5000]}\n\n"
        f"Detailed Scraped Content:\n"
        f"{state['scraped_content'][:5000]}"
    )

    def run_writer(model_name):

        writer_chain = build_writer_chain(model_name)

        return writer_chain.invoke({
            "topic": topic,
            "research": research_combined
        })

    state["report"] = invoke_with_fallback(
        "Writer Chain",
        run_writer
    )

    print("\nFinal Report:\n", state["report"])


    # ------------------------------------------------------
    # STEP 4: CRITIC CHAIN
    # ------------------------------------------------------

    print("\n", "=" * 50)
    print("Step 4: Critic Agent Working")
    print("=" * 50, "\n")

    def run_critic(model_name):

        critic_chain = build_critic_chain(model_name)

        return critic_chain.invoke({
            "report": state["report"]
        })

    state["feedback"] = invoke_with_fallback(
        "Critic Chain",
        run_critic
    )

    print("\nCritic Report:\n", state["feedback"])


    # ------------------------------------------------------
    # RETURN FINAL RESULTS
    # ------------------------------------------------------

    return state


# ==========================================================
# 4. APPLICATION ENTRY POINT
# ==========================================================

if __name__ == "__main__":

    topic = input("\nEnter Research Topic: ").strip()

    if not topic:

        print("Please enter a valid topic.")

    else:

        try:

            result = run_research_pipeline(topic)

            print("\n" + "=" * 50)
            print("Research Pipeline Completed Successfully")
            print("=" * 50)

        except Exception as error:

            print("\nResearch Pipeline Failed.")
            print(f"Error: {error}")
            print("=" * 50)