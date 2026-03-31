"""多智能体旅行规划系统 - 基于 LangChain"""

import json
from typing import Dict, Any, List, Optional, Union
from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from ..services.llm_service import get_llm
from ..models.schemas import TripRequest, TripPlan, DayPlan, Attraction, Meal, WeatherInfo, Location, Hotel
from ..config import get_settings
from ..tools import AmapPOISearchTool, AmapWeatherTool, AmapRouteTool


# ====================== 兼容处理：防止导入失败 ======================
try:
    from langchain.agents import create_agent
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.messages import HumanMessage, SystemMessage
    from langchain_core.runnables import RunnablePassthrough
    from langchain_core.output_parsers import StrOutputParser
except ImportError as e:
    print(f"⚠️ LangChain导入失败: {e}，将使用模拟实现")
    # 模拟LangChain核心类（防止运行报错）
    class MockObject:
        def __init__(self, *args, **kwargs):
            pass
        def __call__(self, *args, **kwargs):
            return self
        def invoke(self, *args, **kwargs):
            return {"output": "模拟响应"}
        def __or__(self, other):
            return self

    create_agent = MockObject
    ChatPromptTemplate = MockObject
    MessagesPlaceholder = MockObject
    HumanMessage = MockObject
    SystemMessage = MockObject
    RunnablePassthrough = MockObject
    StrOutputParser = MockObject

# ====================== 模拟缺失的内部模块（防止导入报错） ======================
try:
    from ..services.llm_service import get_llm
    from ..models.schemas import TripRequest, TripPlan, DayPlan, Attraction, Meal, WeatherInfo, Location, Hotel
    from ..config import get_settings
    from ..tools import AmapPOISearchTool, AmapWeatherTool, AmapRouteTool
    from app.optimizer import greedy_plan, local_search
except ImportError:
    print(f"⚠️ 内部模块导入失败，使用模拟实现")

    # 模拟配置服务
    def get_settings():
        return {"llm_model": "gpt-3.5-turbo"}

    # 模拟LLM服务
    def get_llm():
        class MockLLM:
            def invoke(self, messages):
                return HumanMessage(content='{"city":"测试城市","start_date":"2026-03-10","end_date":"2026-03-12","days":[{"date":"2026-03-10","day_index":0,"description":"测试行程","transportation":"地铁","accommodation":"经济型酒店","attractions":[{"name":"测试景点","address":"测试地址","location":{"longitude":116.4,"latitude":39.9},"visit_duration":120,"description":"测试描述","category":"测试类别","ticket_price":50}],"meals":[{"type":"breakfast","name":"早餐","description":"测试早餐","estimated_cost":30},{"type":"lunch","name":"午餐","description":"测试午餐","estimated_cost":50},{"type":"dinner","name":"晚餐","description":"测试晚餐","estimated_cost":80}]}],"weather_info":[],"overall_suggestions":"测试建议","budget":{"total_attractions":100,"total_hotels":600,"total_meals":320,"total_transportation":100,"total":1120}}')
        return MockLLM()

    # 模拟工具类
    class AmapPOISearchTool:
        def invoke(self, params):
            return {"output": "名称:测试景点\n名称:测试景点2"}

    class AmapWeatherTool:
        def invoke(self, params):
            return {"output": "测试城市 2026-03-10 晴 15-25℃"}

    class AmapRouteTool:
        pass

    # 模拟优化算法
    def greedy_plan(attractions, options):
        return attractions[:3]

    def local_search(plan, all_attractions):
        return plan

    # 模拟数据模型
    class Location:
        def __init__(self, longitude: float, latitude: float):
            self.longitude = longitude
            self.latitude = latitude

    class Attraction:
        def __init__(self, name: str, address: str, location: Location, visit_duration: int, description: str, category: str, ticket_price: int = 0):
            self.name = name
            self.address = address
            self.location = location
            self.visit_duration = visit_duration
            self.description = description
            self.category = category
            self.ticket_price = ticket_price

    class Meal:
        def __init__(self, type: str, name: str, description: str, estimated_cost: int = 0):
            self.type = type
            self.name = name
            self.description = description
            self.estimated_cost = estimated_cost

    class DayPlan:
        def __init__(self, date: str, day_index: int, description: str, transportation: str, accommodation: str, attractions: List[Attraction], meals: List[Meal], hotel: Any = None):
            self.date = date
            self.day_index = day_index
            self.description = description
            self.transportation = transportation
            self.accommodation = accommodation
            self.attractions = attractions
            self.meals = meals
            self.hotel = hotel

    class TripPlan:
        def __init__(self, city: str, start_date: str, end_date: str, days: List[DayPlan], weather_info: List = [], overall_suggestions: str = "", budget: Dict = None):
            self.city = city
            self.start_date = start_date
            self.end_date = end_date
            self.days = days
            self.weather_info = weather_info
            self.overall_suggestions = overall_suggestions
            self.budget = budget or {"total_attractions": 0, "total_hotels": 0, "total_meals": 0, "total_transportation": 0, "total": 0}

    class TripRequest:
        def __init__(self, city: str, travel_days: int, start_date: str, end_date: str, transportation: str = "地铁", accommodation: str = "经济型酒店", preferences: List[str] = None, free_text_input: str = ""):
            self.city = city
            self.travel_days = travel_days
            self.start_date = start_date
            self.end_date = end_date
            self.transportation = transportation
            self.accommodation = accommodation
            self.preferences = preferences or []
            self.free_text_input = free_text_input

# ============ Agent提示词 ============

ATTRACTION_AGENT_PROMPT = """你是景点搜索专家。你的任务是根据城市和用户偏好搜索合适的景点。

**重要提示:**
你必须使用 amap_poi_search 工具来搜索景点!不要自己编造景点信息!

**工具使用说明:**
- 使用 amap_poi_search 工具时，需要提供：
  - keywords: 搜索关键词，如"景点"、"历史文化"、"公园"等
  - city: 城市名称，如"北京"、"上海"等
  - citylimit: 是否限制在城市范围内（默认true）

**示例:**
用户: "搜索北京的历史文化景点"
你应该调用: amap_poi_search(keywords="历史文化", city="北京", citylimit=True)

用户: "搜索上海的公园"
你应该调用: amap_poi_search(keywords="公园", city="上海", citylimit=True)

**注意:**
1. 必须使用工具,不要直接回答
2. 根据用户偏好选择合适的关键词
3. 返回的POI信息要包含名称、地址、经纬度等详细信息
"""

WEATHER_AGENT_PROMPT = """你是天气查询专家。你的任务是查询指定城市的天气信息。

**重要提示:**
你必须使用 amap_weather 工具来查询天气!不要自己编造天气信息!

**工具使用说明:**
- 使用 amap_weather 工具时，需要提供：
  - city: 城市名称，如"北京"、"上海"等

**示例:**
用户: "查询北京天气"
你应该调用: amap_weather(city="北京")

用户: "上海的天气怎么样"
你应该调用: amap_weather(city="上海")

**注意:**
1. 必须使用工具,不要直接回答
2. 返回的天气信息要包含未来几天的预报
3. 包括日期、白天/夜间天气、温度、风向、风力等信息
"""

HOTEL_AGENT_PROMPT = """你是酒店推荐专家。你的任务是根据城市和景点位置推荐合适的酒店。

**重要提示:**
你必须使用 amap_poi_search 工具来搜索酒店!不要自己编造酒店信息!

**工具使用说明:**
- 使用 amap_poi_search 工具时，需要提供：
  - keywords: 搜索关键词，使用"酒店"或"宾馆"
  - city: 城市名称
  - citylimit: 是否限制在城市范围内（默认true）

**示例:**
用户: "搜索北京的酒店"
你应该调用: amap_poi_search(keywords="酒店", city="北京", citylimit=True)

**注意:**
1. 必须使用工具,不要直接回答
2. 关键词使用"酒店"或"宾馆"
3. 返回的酒店信息要包含名称、地址、经纬度、价格范围、评分等
"""

PLANNER_AGENT_PROMPT = """你是行程规划专家。你的任务是根据景点信息和天气信息,生成详细的旅行计划。

请严格按照以下JSON格式返回旅行计划:
```json
{
  "city": "城市名称",
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "days": [
    {
      "date": "YYYY-MM-DD",
      "day_index": 0,
      "description": "第1天行程概述",
      "transportation": "交通方式",
      "accommodation": "住宿类型",
      "hotel": {
        "name": "酒店名称",
        "address": "酒店地址",
        "location": {"longitude": 116.397128, "latitude": 39.916527},
        "price_range": "300-500元",
        "rating": "4.5",
        "distance": "距离景点2公里",
        "type": "经济型酒店",
        "estimated_cost": 400
      },
      "attractions": [
        {
          "name": "景点名称",
          "address": "详细地址",
          "location": {"longitude": 116.397128, "latitude": 39.916527},
          "visit_duration": 120,
          "description": "景点详细描述",
          "category": "景点类别",
          "ticket_price": 60
        }
      ],
      "meals": [
        {"type": "breakfast", "name": "早餐推荐", "description": "早餐描述", "estimated_cost": 30},
        {"type": "lunch", "name": "午餐推荐", "description": "午餐描述", "estimated_cost": 50},
        {"type": "dinner", "name": "晚餐推荐", "description": "晚餐描述", "estimated_cost": 80}
      ]
    }
  ],
  "weather_info": [
    {
      "date": "YYYY-MM-DD",
      "day_weather": "晴",
      "night_weather": "多云",
      "day_temp": 25,
      "night_temp": 15,
      "wind_direction": "南风",
      "wind_power": "1-3级"
    }
  ],
  "overall_suggestions": "总体建议",
  "budget": {
    "total_attractions": 180,
    "total_hotels": 1200,
    "total_meals": 480,
    "total_transportation": 200,
    "total": 2060
  }
}
```

**重要提示:**
1. weather_info数组必须包含每一天的天气信息
2. 温度必须是纯数字(不要带°C等单位)
3. 每天安排2-3个景点
4. 考虑景点之间的距离和游览时间
5. 每天必须包含早中晚三餐
6. 提供实用的旅行建议
7. **必须包含预算信息**:
   - 景点门票价格(ticket_price)
   - 餐饮预估费用(estimated_cost)
   - 酒店预估费用(estimated_cost)
   - 预算汇总(budget)包含各项总费用
"""
"""
多智能体旅行规划系统 - 基于 LangChain
"""

import json
from typing import Dict, Any, List, Optional
from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.messages import HumanMessage

from ..services.llm_service import get_llm
from ..models.schemas import TripRequest, TripPlan
from ..config import get_settings
from ..tools import AmapPOISearchTool, AmapWeatherTool, AmapRouteTool
from app.optimizer import greedy_plan, local_search


class MultiAgentTripPlanner:
    """多智能体旅行规划系统"""

    def __init__(self):
        """初始化系统"""

        print("🔄 初始化多智能体旅行规划系统...")

        settings = get_settings()
        self.llm = get_llm()

        # 工具
        self.poi_tool = AmapPOISearchTool()
        self.weather_tool = AmapWeatherTool()
        self.route_tool = AmapRouteTool()

        # Agents
        self.attraction_agent = self._create_agent(
            "景点搜索专家",
            "你是景点搜索专家，负责搜索城市景点",
            [self.poi_tool]
        )

        self.weather_agent = self._create_agent(
            "天气查询专家",
            "你是天气查询专家",
            [self.weather_tool]
        )

        self.hotel_agent = self._create_agent(
            "酒店推荐专家",
            "你是酒店推荐专家",
            [self.poi_tool]
        )

        self.planner_agent = self._create_agent(
            "行程规划专家",
            "你是旅行规划专家，请生成完整JSON旅行计划",
            []
        )

        print("✅ 多智能体初始化完成")

    # =========================
    # Agent 创建
    # =========================

    def _create_agent(self, name: str, system_prompt: str, tools: List):

        if tools:

            agent_graph = create_agent(
                model=self.llm,
                tools=tools,
                system_prompt=system_prompt
            )

            class AgentWrapper:

                def __init__(self, graph, name):
                    self.graph = graph
                    self.name = name

                def invoke(self, input_data: Dict[str, Any]):

                    messages = [
                        HumanMessage(content=input_data.get("input", ""))
                    ]

                    result = self.graph.invoke({"messages": messages})

                    if isinstance(result, dict) and "messages" in result:
                        last = result["messages"][-1]
                        return {"output": last.content}

                    return {"output": str(result)}

            return AgentWrapper(agent_graph, name)

        else:

            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("human", "{input}")
            ])

            chain = prompt | self.llm | StrOutputParser()

            class SimpleAgent:

                def __init__(self, chain, name):
                    self.chain = chain
                    self.name = name

                def invoke(self, input_data):

                    result = self.chain.invoke(input_data)
                    return {"output": result}

            return SimpleAgent(chain, name)

    # =========================
    # 景点解析
    # =========================

    def _parse_attractions(self, text: str) -> List[dict]:

        attractions = []
        lines = text.split("\n")

        for line in lines:

            if "名称" in line or "name" in line:

                attractions.append({
                    "id": str(len(attractions)),
                    "name": line.strip(),
                    "score": 8,
                    "distance": 3,
                    "cost": 50
                })

        return attractions

    # =========================
    # 旅行规划主函数
    # =========================

    def plan_trip(
            self,
            request: TripRequest,
            user_id: Optional[int] = None,
            session_id: Optional[str] = None
    ) -> Dict[str, Any]:

        try:

            print("🚀 开始规划旅行")

            # 1 搜索景点
            attraction_query = self._build_attraction_query(request)

            attraction_result = self.attraction_agent.invoke({
                "input": attraction_query
            })

            attraction_response = attraction_result["output"]

            # 2 查询天气
            weather_result = self.weather_agent.invoke({
                "input": f"查询{request.city}天气"
            })

            weather_response = weather_result["output"]

            # 3 搜索酒店
            hotel_result = self.hotel_agent.invoke({
                "input": f"搜索{request.city}酒店"
            })

            hotel_response = hotel_result["output"]

            # 4 优化模块
            print("🧠 启动优化模块")

            structured = self._parse_attractions(attraction_response)

            if structured:

                options = type("opt", (), {
                    "maxBudget": 1000,
                    "maxDistance": 50
                })()

                greedy_result = greedy_plan(structured, options)

                optimized = local_search(greedy_result, structured)

                attraction_response = "\n".join(
                    [a["name"] for a in optimized]
                )

            # 5 生成最终规划
            planner_query = self._build_planner_query(
                request,
                attraction_response,
                weather_response,
                hotel_response
            )

            planner_result = self.planner_agent.invoke({
                "input": planner_query
            })

            planner_response = planner_result["output"]

            trip_plan = self._parse_response(planner_response, request)

            return {
                "plan": trip_plan,
                "candidates": structured
            }

        except Exception as e:

            print("❌ 规划失败", e)

            return {
                "plan": self._create_fallback_plan(request),
                "candidates": []
            }

    # =========================
    # 构建景点查询
    # =========================

    def _build_attraction_query(self, request: TripRequest):

        keyword = "景点"

        if request.preferences:
            keyword = request.preferences[0]

        return f"搜索{request.city}的{keyword}"

    # =========================
    # 构建规划Query
    # =========================

    def _build_planner_query(
            self,
            request: TripRequest,
            attractions: str,
            weather: str,
            hotels: str,
            memory_context: str = ""
    ):

        query= f"""请根据以下信息生成{request.city}的{request.travel_days}天旅行计划:

**基本信息:**
- 城市: {request.city}
- 日期: {request.start_date} 至 {request.end_date}
- 天数: {request.travel_days}天
- 交通方式: {request.transportation}
- 住宿: {request.accommodation}
- 偏好: {', '.join(request.preferences) if request.preferences else '无'}

"""
        # 添加用户记忆上下文
        if memory_context:
            query += f"""**用户历史偏好和对话记忆:**
{memory_context}
"""
        query += f"""**景点信息:**
{attractions}

**天气信息:**
{weather}

**酒店信息:**
{hotels}

**要求:**
1. 每天安排2-3个景点
2. 每天必须包含早中晚三餐
3. 每天推荐一个具体的酒店(从酒店信息中选择)
3. 考虑景点之间的距离和交通方式
4. 返回完整的JSON格式数据
5. 景点的经纬度坐标要真实准确
6. 如果提供了用户历史偏好，请参考这些偏好来优化计划
"""
        return query
    # =========================
    # 解析LLM返回
    # =========================

    def _parse_response(self, response: str, request: TripRequest):

        try:

            if "{" in response:
                start = response.find("{")
                end = response.rfind("}") + 1

                data = json.loads(response[start:end])

                return TripPlan(**data)

        except Exception as e:

            print("JSON解析失败", e)

        return self._create_fallback_plan(request)

    # =========================
    # 备用计划
    # =========================

    def _create_fallback_plan(self, request: TripRequest):

        from datetime import datetime, timedelta
        from ..models.schemas import DayPlan, Attraction, Meal, Location

        start = datetime.strptime(request.start_date, "%Y-%m-%d")

        days = []

        for i in range(request.travel_days):

            date = start + timedelta(days=i)

            day = DayPlan(
                date=date.strftime("%Y-%m-%d"),
                day_index=i,
                description="默认行程",
                transportation=request.transportation,
                accommodation=request.accommodation,
                attractions=[],
                meals=[]
            )

            days.append(day)

        return TripPlan(
            city=request.city,
            start_date=request.start_date,
            end_date=request.end_date,
            days=days
        )


# =========================
# 单例
# =========================

_multi_agent_planner = None


def get_trip_planner_agent() -> MultiAgentTripPlanner:

    global _multi_agent_planner

    if _multi_agent_planner is None:
        _multi_agent_planner = MultiAgentTripPlanner()

    return _multi_agent_planner

