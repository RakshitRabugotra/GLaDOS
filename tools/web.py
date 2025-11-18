from pydantic import BaseModel, Field
from langchain.tools import StructuredTool
import webbrowser


class SearchWeb(BaseModel):
    target: str = Field(description="The query to search on web")


# Tools for our toolkit
def youtube(target: str) -> None:
    url_schema = f"https://www.youtube.com/results?search_query={target}"
    return webbrowser.open(url_schema)

def google(target: int) -> None:
    url_schema = f"https://www.google.com/search?q={target}"
    return webbrowser.open(url_schema)


# Creation of our tool
search_youtube = StructuredTool.from_function(
    func=youtube,
    name="search_youtube",
    description="Search Youtube with some target query",
    args_schema=SearchWeb,
)

search_google = StructuredTool.from_function(
    func=google,
    name="search_google",
    description="Search Google with some target query",
    args_schema=SearchWeb,
)


class WebToolKit:

    @staticmethod
    def get_tools() -> list:
        return [
            search_youtube,
            search_google,
        ]
