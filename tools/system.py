from pydantic import BaseModel, Field
from langchain.tools import StructuredTool
import screen_brightness_control as sbc


class SetBrightness(BaseModel):
    target: int = Field(description="The target brightness level to set")


def s_brightness(target: int) -> None:
    return sbc.set_brightness(target)


# Creation of our tool
set_brightness = StructuredTool.from_function(
    func=s_brightness,
    name="set_brightness",
    description="Set screen brightness",
    args_schema=SetBrightness,
)


class BrightnessToolKit:

    @staticmethod
    def get_tools() -> list:
        return [
            set_brightness
        ]
