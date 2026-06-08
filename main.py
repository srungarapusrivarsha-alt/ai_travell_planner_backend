from fastapi import FastAPI,Query
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langchain.tools import tool
from tavily import TavilyClient
from dotenv import load_dotenv
load_dotenv()
import os
import requests
app=FastAPI()
OPENWEATHER_API_KEY=os.getenv("OPENWEATHER_API_KEY")

llm=ChatGroq(
    model="openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY")
)
client = TavilyClient(
    api_key=os.getenv("TAVILY_API_KEY")
)
@tool
def weather_tool(city:str):
    """Get the current weather information for a city from OpenWeatherMap.
    Use this tool whenever the user asks about weather, temperature,
    rain, humidity, forecast, umbrella recommendation, or climate conditions."""
    response= requests.get(
    f"https://api.openweathermap.org/data/2.5/weather"
    f"?q={city}"
    f"&appid={OPENWEATHER_API_KEY}"
    f"&units=metric"
)

    print(response.status_code)
    print(response.text)
    if response.status_code != 200:
        return "City not found"

    data = response.json()

    return {
        "city": data["name"],
        "temperature": data["main"]["temp"],
        "humidity": data["main"]["humidity"],
        "condition": data["weather"][0]["description"]
    }
@tool
def web_tool(question:str):
    """ search the web """
    result = client.search(
        query=question,
        max_results=5
    )
    return result
@tool
def budget_calculator_tool(
    city: str,
    days: int,
    people: int,
    hotel: float,
    food: float,
    activities: float,
    transport: float
) -> dict:
    """Calculate total trip budget based on manual cost inputs."""
    return {
        "city": city,
        "hotel": hotel * days,
        "food": food * days * people,
        "activities": activities * days * people,
        "transport": transport * days,
        "total": (hotel * days) + (food * days * people) + (activities * days * people) + (transport * days)
    }
agent = create_agent(
    model=llm,
    tools=[weather_tool,web_tool,budget_calculator_tool]
)
@app.get("/")
def home():
    return{
        "msg":"api running successfully"
    }
@app.post("/get_weather")
def incoming_weather(city: str = Query(...)):
    result = agent.invoke({
        "messages": [{"role": "user", "content": f"Give weather details for {city}"}]
    })
    last_message = result["messages"][-1].content
    return last_message 
@app.post("/get_web")
def incoming_web(question:str=Query(...)):
    result=agent.invoke({"messages":[{"role":"user","content":question}]})
    return result
@app.post("/calculate_budget")
def calculate_budget(
    city: str = Query(...),
    days: int = Query(...),
    people: int = Query(...),
    hotel: float = Query(...),
    food: float = Query(...),
    activities: float = Query(...),
    transport: float = Query(...)
):
    result = budget_calculator_tool.invoke({
        "city": city, "days": days, "people": people,
        "hotel": hotel, "food": food,
        "activities": activities, "transport": transport
    })
    return result