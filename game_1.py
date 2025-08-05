from linebot.models import FlexSendMessage, MessageEvent,BoxComponent,TextComponent, BubbleContainer, TextMessage, TextSendMessage

def start_game(group_id, user_id,games):
    game = games.get(group_id)
    if not game:
        return FlexSendMessage(
            alt_text="無遊戲資料",
            contents={
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "spacing": "md",
                    "contents": [
                        {"type": "text", "text": "❌ 無法開始遊戲", "weight": "bold", "size": "lg", "color": "#D70040"},
                        {"type": "text", "text": "目前沒有建立遊戲，請先建立遊戲。", "wrap": True}
                    ]
                }
            }
        )

    if user_id != game["host"]:
        return FlexSendMessage(
            alt_text="無權限",
            contents={
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "spacing": "md",
                    "contents": [
                        {"type": "text", "text": "⛔ 權限不足", "weight": "bold", "size": "lg", "color": "#D70040"},
                        {"type": "text", "text": "只有主持人可以開始遊戲。", "wrap": True}
                    ]
                }
            }
        )

    if game["started"]:
        return FlexSendMessage(
            alt_text="遊戲已開始",
            contents={
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "spacing": "md",
                    "contents": [
                        {"type": "text", "text": "🎮 遊戲已經開始！", "weight": "bold", "size": "lg", "color": "#FFD700"},
                        {"type": "text", "text": "無需再次啟動。", "wrap": True}
                    ]
                }
            }
        )

    if len(game["players"]) == 0:
        return FlexSendMessage(
            alt_text="玩家不足",
            contents={
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "spacing": "md",
                    "contents": [
                        {"type": "text", "text": "⚠️ 玩家不足", "weight": "bold", "size": "lg", "color": "#FFA500"},
                        {"type": "text", "text": "至少要有一位玩家加入才能開始遊戲。", "wrap": True}
                    ]
                }
            }
        )

    game["started"] = True
    first_player_id = game["order"][game["turn"]]
    first_player_name = game["players"].get(first_player_id, "下一位玩家")

    return FlexSendMessage(
        alt_text="遊戲開始",
        contents={
            "type": "bubble",
            "hero": {
                "type": "image",
                "url": "https://cataas.com/cat?random=1",  # 可替換為你自己的遊戲圖片
                "size": "full",
                "aspectRatio": "16:9",
                "aspectMode": "cover"
            },
            "body": {
                "type": "box",
                "layout": "vertical",
                "spacing": "md",
                "contents": [
                    {"type": "text", "text": "🎲 遊戲開始！", "weight": "bold", "size": "xl", "color": "#1DB446"},
                    {"type": "text", "text": f"範圍是 {game['min']} ~ {game['max']}，", "wrap": True},
                    {"type": "text", "text": f"輪到 {first_player_name} 猜數字囉！", "wrap": True}
                ]
            }
        }
    )


def process_guess(group_id, user_id, guess,games,scores):
    game = games[group_id]
    if not game["started"]:
        return FlexSendMessage(
            alt_text="遊戲尚未開始",
            contents={
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {"type": "text", "text": "⏳ 遊戲尚未開始", "weight": "bold", "size": "lg", "color": "#FFA500"},
                        {"type": "text", "text": "請等待主持人開始遊戲。", "wrap": True}
                    ]
                }
            }
        )

    if user_id not in game["players"]:
        return FlexSendMessage(
            alt_text="尚未加入遊戲",
            contents={
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {"type": "text", "text": "🚫 無法猜數字", "weight": "bold", "size": "lg", "color": "#FF0000"},
                        {"type": "text", "text": "你還沒加入遊戲，請先加入才能猜數字。", "wrap": True}
                    ]
                }
            }
        )

    current_player_id = game["order"][game["turn"]]
    if user_id != current_player_id:
        current_player_name = game["players"].get(current_player_id, "下一位玩家")
        return FlexSendMessage(
            alt_text="不是你的回合",
            contents={
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {"type": "text", "text": "⏱️ 還沒輪到你", "weight": "bold", "size": "lg", "color": "#666666"},
                        {"type": "text", "text": f"請等 {current_player_name} 猜完後再輪到你喔！", "wrap": True}
                    ]
                }
            }
        )

    answer = game["answer"]
    min_val = game["min"]
    max_val = game["max"]
    display_name = game["players"][user_id]

    if guess < answer:
        game["min"] = max(min_val, guess + 1)
        hint = "📉 太小了，再試試看！"
    elif guess > answer:
        game["max"] = min(max_val, guess - 1)
        hint = "📈 太大了，再試試看！"
    else:
        group_scores = scores.setdefault(group_id, {})
        group_scores[user_id] = group_scores.get(user_id, 0) + 1
        del games[group_id]
        return FlexSendMessage(
            alt_text="猜對了！",
            contents={
                "type": "bubble",
                "hero": {
                    "type": "image",
                    "url": "https://cataas.com/cat?random=1",  # 可替換為你自己的慶祝圖片
                    "size": "full",
                    "aspectRatio": "16:9",
                    "aspectMode": "cover"
                },
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "spacing": "md",
                    "contents": [
                        {"type": "text", "text": f"🎉 恭喜 {display_name} 猜對了！", "weight": "bold", "size": "xl", "color": "#1DB446"},
                        {"type": "text", "text": f"終極密碼是 {answer}！", "wrap": True},
                        {"type": "text", "text": "輸入「建立遊戲 min max」可以重新開始一局喔！", "wrap": True}
                    ]
                }
            }
        )

    # 換下一個玩家猜
    game["turn"] = (game["turn"] + 1) % len(game["order"])
    next_player_id = game["order"][game["turn"]]
    next_player_name = game["players"].get(next_player_id, "下一位玩家")

    remaining = game["max"] - game["min"] + 1

    return FlexSendMessage(
        alt_text="猜數字提示",
        contents={
            "type": "bubble",
            "body": {
                "type": "box",
                "layout": "vertical",
                "spacing": "md",
                "contents": [
                    {"type": "text", "text": hint, "weight": "bold", "size": "lg"},
                    {"type": "text", "text": f"目前範圍：{game['min']} ~ {game['max']}", "wrap": True},
                    {"type": "text", "text": f"剩下可猜數字：{remaining} 個", "wrap": True},
                    {"type": "text", "text": f"🔜 下一位：{next_player_name}", "wrap": True}
                ]
            }
        }
    )

