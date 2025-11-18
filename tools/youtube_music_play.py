# Custom imports
from tools.scraper import scrape_url

# Langchain imports
from langchain_openai import OpenAIEmbeddings
from langchain_core.tools import InjectedToolArg, tool
from sklearn.metrics.pairwise import cosine_similarity
from pydantic import BaseModel, Field
from typing import Annotated
import numpy as np
import webbrowser

# Initialize an embedding model for similarity search
embedding = OpenAIEmbeddings(model="text-embedding-3-large")


def fetch_youtube_videos(video_name: str, k: int = 3) -> list[dict[str, str]] | None:
    """
    Use this to fetch youtube videos relevant to the given video_name
    Args:
        query (str): The query to search on youtube as directed by user

    Returns:
        List of youtube videos along with (title, description, url)
        or None, if some error occurs
    """
    # We will create a search url and then search on youtube for these videos
    url = "https://www.youtube.com/results?search_query=" + video_name

    # Now we will get the title, description, and url from this video
    yt_selectors = {
        "title": "#video-title > yt-formatted-string",
        "description": "#dismissible > div > div.metadata-snippet-container.style-scope.ytd-video-renderer.style-scope.ytd-video-renderer > yt-formatted-string > span:nth-child(3)",
        "url": ("a#video-title", "href"),
    }
    # Get the result from youtube
    success, response = scrape_url(url, yt_selectors, k)

    # If we got the data, return it
    if success:
        return response
    # Else, return none
    return None


@tool
def launch_most_appropriate_url(query: str, k: int = 5):
    """
    Launches most appropriate youtube url by fetching video options and then launching it
    Args:
        query (str): The query from user about youtube used for similarity search
        video_name (str): The video name to search on youtube to get videos
        k (int): The number of video to fetch from youtube
    Returns:
        None if successful in finding the url (Launches the url through webbrowser) else on error returns False
    """

    options = fetch_youtube_videos(query, k)
    if not options:
        return False

    # Embed the documents
    documents = list(
        map(lambda video: video["title"] + " " + video["description"], options)
    )
    document_embeddings = embedding.embed_documents(documents)
    # Embed the query
    query_embedding = embedding.embed_query(query)
    scores = cosine_similarity([query_embedding], document_embeddings)[0]

    try:
        matching_url = options[np.argmax(scores)]['url']
    except Exception as e:
        matching_url = None
    finally:
        if matching_url:
            webbrowser.open(matching_url)
        else:
            return False


class YouTubeMusicPlayToolkit:

    def get_tools():
        return [launch_most_appropriate_url]


if __name__ == "__main__":

    query = "Play Timeless by weekend on youtube"
    # video_name="Gulab by Mitraz"
    # Simulate the workflow of these tools
    options = launch_most_appropriate_url.invoke(
        {"query": query, "video_name": query, "k": 3}
    )
