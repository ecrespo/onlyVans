"""Welcome to Reflex! This file outlines the steps to create a basic app."""

import reflex as rx
import uuid
import json
import plotly.graph_objects as go
import plotly.io as pio
from typing import Any

from onlyVans.scout.graph import Agent
from onlyVans.scout.prompts import prompts
from rxconfig import config

from pydantic import BaseModel

class Message(BaseModel):
    role: str
    content: str
    type: str = "text"
    chart_data: Any = None

class State(rx.State):
    """The app state."""
    messages: list[Message] = [
        Message(role="assistant", content="Hello! I am Scout. How can I help you today?")
    ]
    processing: bool = False
    thread_id: str = str(uuid.uuid4())
    input_value: str = ""

    def handle_submit(self, form_data: dict):
        user_message = self.input_value
        if not user_message:
            return
        
        # Add user message
        self.messages.append(Message(role="user", content=user_message))
        self.processing = True
        self.input_value = ""
        yield rx.call_script("document.getElementById('chat-end').scrollIntoView({ behavior: 'smooth' })")

        # Initialize agent
        agent = Agent(
            name="Scout",
            system_prompt=prompts.scout_system_prompt,
            model="gpt-4.1-mini-2025-04-14",
            temperature=0.1
        )
        
        config_graph = {
            "configurable": {
                "thread_id": self.thread_id
            }
        }
        
        # Add placeholder for assistant response
        self.messages.append(Message(role="assistant", content=""))
        yield rx.call_script("document.getElementById('chat-end').scrollIntoView({ behavior: 'smooth' })")

        current_response = ""
        try:
            # Stream response
            result = agent.stream(user_message, config=config_graph)
            
            for message_chunk in result:
                if message_chunk and isinstance(message_chunk, str):
                   current_response += message_chunk
                   self.messages[-1].content = current_response
                   yield rx.call_script("document.getElementById('chat-end').scrollIntoView({ behavior: 'smooth' })")
            
            # Check for chart in thread state
            thread_state = agent.runnable.get_state(config=config_graph)
            if "chart_json" in thread_state.values:
                chart_json = thread_state.values["chart_json"]
                # Ensure chart_json is a valid string and not empty
                if chart_json and isinstance(chart_json, str) and chart_json.strip():
                    try:
                        # Parse JSON to Figure for rx.plotly
                        chart_fig = pio.from_json(chart_json)
                        self.messages.append(
                            Message(
                                role="assistant",
                                content="Here is the visualization:",
                                type="chart",
                                chart_data=chart_fig
                            )
                        )
                        yield rx.call_script("document.getElementById('chat-end').scrollIntoView({ behavior: 'smooth' })")
                    except json.JSONDecodeError:
                         # Handle invalid JSON silently or log if needed
                         pass

        except Exception as e:
            self.messages[-1].content += f"\nError: {str(e)}"
        
        self.processing = False


def message_style(role: rx.Var) -> dict:
    return {
        "bg": rx.cond(role == "user", rx.color("blue", 3), rx.color("gray", 3)),
        "color": rx.color("slate", 12),
        "align_self": rx.cond(role == "user", "flex-end", "flex-start"),
        "margin_left": rx.cond(role == "user", "20%", "0px"),
        "margin_right": rx.cond(role == "user", "0px", "20%"),
    }

def chat_bubble(message: Message) -> rx.Component:
    return rx.box(
        rx.cond(
            message.type == "chart",
            rx.plotly(data=message.chart_data, height="400px"),
            rx.markdown(message.content)
        ),
        padding="1em",
        border_radius="1em",
        width="fit-content",
        **message_style(message.role)
    )

def chat_row(message: Message) -> rx.Component:
    return rx.hstack(
        rx.cond(
            message.role == "assistant",
             rx.avatar(fallback="RB", icon="bot", variant="solid", color_scheme="gray"),
             rx.box(), # Spacer
        ),
        chat_bubble(message),
        rx.cond(
            message.role == "user",
             rx.avatar(fallback="US", icon="user", variant="solid", color_scheme="blue"),
             rx.box(),
        ),
        width="100%",
        justify=rx.cond(message.role == "user", "end", "start"),
        padding_y="0.5em",
        align_items="end"
    )


def index() -> rx.Component:
    return rx.container(
        rx.color_mode.button(position="top-right"),
        rx.vstack(
            rx.heading("OnlyVans Scout Agent", size="8", align="center"),
            rx.scroll_area(
                rx.vstack(
                    rx.foreach(State.messages, chat_row),
                    rx.box(id="chat-end"),
                    width="100%",
                    spacing="4",
                ),
                height="70vh",
                width="100%",
                type="always",
                scrollbars="vertical",
                padding="2em",
                border="1px solid #eaeaea",
                border_radius="1em",
            ),
            rx.form(
                rx.hstack(
                    rx.input(
                        placeholder="Ask something...",
                        id="message",
                        width="100%",
                        value=State.input_value,
                        on_change=State.set_input_value,
                    ),
                    rx.button(
                        rx.cond(State.processing, rx.spinner(), rx.icon("send")),
                        type="submit",
                        disabled=State.processing,
                    ),
                    width="100%",
                ),
                on_submit=State.handle_submit,
                width="100%",
            ),
            width="100%",
            height="100vh",
            spacing="5",
            justify="center",
            padding_top="2em"
        ),
        size="3",
    )

app = rx.App()
app.add_page(index)
