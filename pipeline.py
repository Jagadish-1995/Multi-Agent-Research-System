from agents import build_search_agent, build_reader_agent, writer_chain, critic_chain

def run_research_pipeline(topic : str) -> dict:

    state = {}

    #Search Agent Working
    print("\n", "=" * 50)
    print('Step - 1 Search Agent Working')
    print("=" * 50, "\n")


    search_agent = build_search_agent()
    search_results = search_agent.invoke({
        "messages" : [('user', f'Find recent, reliable and detailed information about{topic}')]
    })

    state['search_results']= search_results['messages'][-1].content
    print('\n Search results', state['search_results'])

    #Reader Agent Working
    print("\n", "=" * 50)
    print('Step - 2 Reader Agent Working')
    print("=" * 50, "\n")

    reader_agent = build_reader_agent()
    reader_result = reader_agent.invoke({
        "messages" : [('user',
                       f"Based on the following search result about {topic}, "
                       f"pick the most relevant URL and scrape it for deeper content.\n\n"
                       f"Search Results:\n{state['search_results'][:800]}"
                       )]
    })

    state['scraped_content'] = reader_result['messages'][-1].content
    print('\n Scraped content', state['scraped_content'])

    print('\n', '=' * 50)
    print('Step - 3 Writer Agent Working')
    print("=" * 50, "\n")

    research_combined = (
        f"Search Results : \n\n{state['search_results']}\n\n"
        f"Detailed Scraped Content : \n {state['scraped_content']}"
    )

    state['report'] = writer_chain.invoke({
        "topic": topic,
        "research": research_combined
    })

    print('\n Final Report \n', state['report'])

    #Critic report
    print('\n', '=' * 50)
    print('Step - 4 Critic Agent Working')
    print("=" * 50, "\n")

    state['feedback'] = critic_chain.invoke({
        "report": state['report']
    })

    print('\n Critic Report \n', state['feedback'])
    
    return state


if __name__ == '__main__':
    topic = input('\nEnter Research Topic: ').strip()
    if not topic:
        print('Please enter a valid topic')
    else:
        result = run_research_pipeline(topic)


