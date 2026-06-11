from langgraph.types import Command
from app.agent.graph import compiled_graph


def main():
    config = {"configurable": {"thread_id": "test-wuhan-v7"}}

    result = compiled_graph.invoke(
        {"user_input": "我想去武汉玩3天，2个人，特种兵节奏", "messages": []}, config
    )
    result = compiled_graph.invoke(Command(resume="skip"), config)
    result = compiled_graph.invoke(Command(resume={"action": "confirm"}), config)

    state = compiled_graph.get_state(config)
    itinerary = state.values.get("itinerary", {})

    cuisine_list = []
    for day_key in sorted(itinerary.keys()):
        day = itinerary[day_key]
        items = day.get("items", [])
        transports = day.get("transports", [])

        print(f"\n📅 {day_key}:")
        for j, item in enumerate(items):
            if item["type"] == "poi":
                print(f"  🏛️ {item['name']} (游玩{item['duration']}h)")
            else:
                cat = item.get('cuisine_category', '?')
                cuisine_list.append(cat)
                print(f"  🍽️ {item['name']} [{item.get('tag', '')}] 菜系={cat} (⭐{item.get('rating', 0)}, ¥{item.get('avg_price', 0)}, 步行{item.get('walk_minutes', 0)}min, 排队{item.get('queue_label', '低')})")

            if j < len(transports):
                t = transports[j]
                print(f"    ↕️ {t['display']}")

    print(f"\n🍴 菜系序列: {cuisine_list}")
    consecutive_same = any(cuisine_list[i] == cuisine_list[i+1] for i in range(len(cuisine_list)-1) if cuisine_list[i])
    print(f"{'❌ 存在连续同质' if consecutive_same else '✅ 无连续同质'}")

    non_meal_cats = {"小吃", "快餐", "连锁快餐", "咖啡甜点", "饮品", "甜品"}
    bad_cats = [c for c in cuisine_list if c in non_meal_cats]
    print(f"{'❌ 存在非正餐类别: ' + str(bad_cats) if bad_cats else '✅ 全部为正餐类别'}")

    unique_cats = set(cuisine_list)
    print(f"📊 菜系种类: {unique_cats}")
    print("\n✅ Done!")


if __name__ == "__main__":
    main()
