from langchain_community.tools import DuckDuckGoSearchRun

search = DuckDuckGoSearchRun(
    backend="google"
)

result = search.invoke("What is Retrieval Augmented Generation?")

print(result)