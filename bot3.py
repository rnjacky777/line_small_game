import random
from flask import Flask, request, abort
from linebot import LineBotApi, WebhookHandler
from linebot.exceptions import InvalidSignatureError
from game_1 import start_game,process_guess
from linebot.models import FlexSendMessage, MessageEvent,BoxComponent,TextComponent, BubbleContainer, TextMessage, TextSendMessage
import logging
app = Flask(__name__)
logging.basicConfig(
    level=logging.INFO,  # 顯示 INFO 以上等級的訊息
    format='%(asctime)s - %(levelname)s - %(message)s'
)
# ⬇️ 替換成你自己的 token 和 secret
ADMIN_ID = ""
LINE_CHANNEL_ACCESS_TOKEN = ''
LINE_CHANNEL_SECRET = ''

games = {}
scores = {}
line_bot_api = LineBotApi(LINE_CHANNEL_ACCESS_TOKEN)
handler = WebhookHandler(LINE_CHANNEL_SECRET)


@app.route("/callback", methods=['POST'])
def callback():
    # 取得 LINE 傳來的簽名
    signature = request.headers['X-Line-Signature']

    # 取得請求內容
    body = request.get_data(as_text=True)
    app.logger.info("Request body: " + body)

    # 驗證簽名
    try:
        handler.handle(body, signature)
    except InvalidSignatureError:
        abort(400)

    return 'OK'


# 處理文字訊息事件


games = {}  # group_id: {...}

def get_display_name(group_id, user_id):
    try:
        profile = line_bot_api.get_group_member_profile(group_id, user_id)
        return profile.display_name
    except:
        return f"玩家{user_id[-4:]}"  # fallback 暱稱

def init_game(group_id, host_id, min_val=1, max_val=100):
    games[group_id] = {
        "host": host_id,
        "min": min_val,
        "max": max_val,
        "answer": random.randint(min_val, max_val),
        "players": {},     # user_id: display_name
        "order": [],
        "turn": 0,
        "started": False,
    }

def join_game(group_id, user_id, display_name):
    game = games[group_id]
    if user_id in game["players"]:
        return FlexSendMessage(
            alt_text="你已經加入過遊戲了喔～",
            contents=BubbleContainer(
                body=BoxComponent(
                    layout="vertical",
                    contents=[
                        TextComponent(text=f"{display_name} 你已經加入過遊戲了喔～", weight="bold", size="md")
                    ]
                )
            )
        )

    game["players"][user_id] = display_name
    game["order"].append(user_id)
    player_list = ", ".join(game["players"].values())

    return FlexSendMessage(
        alt_text="玩家加入成功",
        contents=BubbleContainer(
            body=BoxComponent(
                layout="vertical",
                contents=[
                    TextComponent(text=f"{display_name} 已成功加入遊戲！", weight="bold", size="md", color="#00AA00"),
                    TextComponent(text=f"目前玩家：{player_list}", wrap=True, size="sm", margin="md")
                ]
            )
        )
    )
def leave_game(group_id, user_id):
    game = games.get(group_id)
    if not game or user_id not in game["players"]:
        return FlexSendMessage(
            alt_text="尚未加入遊戲",
            contents=BubbleContainer(
                body=TextComponent(text="❗你目前沒有加入遊戲。")
            )
        )

    if game["started"]:
        return FlexSendMessage(
            alt_text="無法退出",
            contents=BubbleContainer(
                body=TextComponent(text="🚫 遊戲已開始，無法退出！")
            )
        )

    display_name = game["players"].pop(user_id)
    game["order"].remove(user_id)
    bubble = BubbleContainer(
            body=BoxComponent(
                layout="vertical",
                contents=[
                    TextComponent(text=f"👋 {display_name} 已退出遊戲。")
                ],
            )
        )
    return FlexSendMessage(alt_text="玩家退出遊戲", contents=bubble)

def cancel_game(group_id, user_id):
    game = games.get(group_id)
    if not game:
        return FlexSendMessage(
            alt_text="取消遊戲",
            contents={
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {"type": "text", "text": "❌ 沒有遊戲進行中", "weight": "bold", "size": "lg", "color": "#FF5555"},
                        {"type": "text", "text": "目前沒有正在進行的遊戲。", "size": "sm", "wrap": True}
                    ]
                }
            }
        )

    if user_id != game["host"]:
        return FlexSendMessage(
            alt_text="取消遊戲",
            contents={
                "type": "bubble",
                "body": {
                    "type": "box",
                    "layout": "vertical",
                    "contents": [
                        {"type": "text", "text": "⚠️ 權限不足", "weight": "bold", "size": "lg", "color": "#FFA500"},
                        {"type": "text", "text": "只有主持人可以取消遊戲。", "size": "sm", "wrap": True}
                    ]
                }
            }
        )

    del games[group_id]
    return FlexSendMessage(
        alt_text="取消遊戲",
        contents={
            "type": "bubble",
            "body": {
                "type": "box",
                "layout": "vertical",
                "contents": [
                    {"type": "text", "text": "✅ 遊戲已取消", "weight": "bold", "size": "lg", "color": "#00AA00"},
                    {"type": "text", "text": "主持人已成功取消遊戲。", "size": "sm", "wrap": True}
                ]
            }
        }
    )

@handler.add(MessageEvent, message=TextMessage)
def handle_message(event):
    user_msg = event.message.text.strip()
    user_msg_lower = user_msg.lower()
    source = event.source
    group_id = getattr(source, "group_id", None)
    user_id = source.user_id

    # 管理員指令
    if user_msg_lower == "check my id":
        reply = TextSendMessage(text=f"你的 user ID 是：{user_id}")


    elif user_id == ADMIN_ID and user_msg == "test":
        message = TextSendMessage(text=f"你剛說的是：{user_msg}")
        line_bot_api.push_message(to=user_id, messages=message)

    elif user_msg_lower.startswith("建立遊戲"):
        # 解析建立遊戲參數
        if not group_id:
            reply = TextSendMessage(text="遊戲只能在群組裡建立喔！")

        else:
            parts = user_msg.split()
            if len(parts) != 3:
                reply = TextSendMessage(text="格式錯誤，請輸入「建立遊戲 min max」，例如「建立遊戲 1 100」")

            else:
                try:
                    min_val = int(parts[1])
                    max_val = int(parts[2])
                    if min_val >= max_val:
                        reply = "最小值要小於最大值喔！"
                    else:
                        if group_id in games:
                            reply = "已有遊戲存在，請先取消遊戲後再建立新的。"
                        else:
                            init_game(group_id, user_id, min_val, max_val)
                            display_name = get_display_name(group_id, user_id)
                            reply = TextSendMessage(text= (f"{display_name} 建立遊戲，範圍為 {min_val}~{max_val}。\n"
                                     "請輸入「加入」加入遊戲，主持人輸入「開始遊戲」開始遊戲。"))
                except:
                    reply = TextSendMessage(text="請輸入正確的數字範圍。")


    elif user_msg_lower == "加入":
        if not group_id or group_id not in games:
            reply = TextSendMessage(text="目前沒有正在進行的遊戲，請先建立遊戲！")
        else:
            display_name = get_display_name(group_id, user_id)
            reply = join_game(group_id, user_id, display_name)

    elif user_msg_lower == "退出":
        if not group_id or group_id not in games:
            
            reply = TextSendMessage(text="目前沒有正在進行的遊戲。")
        else:
            reply = leave_game(group_id, user_id)

    elif user_msg_lower == "取消遊戲":
        if not group_id or group_id not in games:
            reply = TextSendMessage(text="目前沒有正在進行的遊戲。")
        else:
            reply = cancel_game(group_id, user_id)

    elif user_msg_lower == "開始遊戲":
        if not group_id or group_id not in games:
            reply = TextSendMessage(text="目前沒有建立遊戲，請先建立遊戲。")
        else:
            reply = start_game(group_id, user_id,games)

    elif user_msg.isdigit():
        if not group_id or group_id not in games:
            reply = TextSendMessage(text="目前沒有正在進行的遊戲。")
        else:
            guess = int(user_msg)
            reply = process_guess(group_id, user_id, guess,games,scores)
    elif user_msg == "積分榜" and group_id:
        if group_id not in scores or not scores[group_id]:
            reply = "目前沒有人有積分喔！"
            line_bot_api.reply_message(event.reply_token, TextSendMessage(text=reply))
            return
        
        group_scores = scores[group_id]
        # 依積分排序，最高分在前
        ranking = sorted(group_scores.items(), key=lambda x: x[1], reverse=True)

        # 組合成 Flex Message 內容
        contents = {
            "type": "bubble",
            "body": {
                "type": "box",
                "layout": "vertical",
                "contents": [
                    {"type": "text", "text": "積分榜", "weight": "bold", "size": "xl", "margin": "md"},
                ] + [
                    {
                        "type": "box",
                        "layout": "baseline",
                        "margin": "md",
                        "contents": [
                            {"type": "text", "text": f"{idx+1}.", "flex": 0, "weight": "bold"},
                            {"type": "text", "text": f"{get_display_name(group_id, user_id)}", "flex": 4},
                            {"type": "text", "text": f"{score} 分", "flex": 2, "align": "end"}
                        ]
                    } for idx, (user_id, score) in enumerate(ranking[:10])
                ]
            }
        }

        reply = FlexSendMessage(alt_text="積分榜", contents=contents)
    else:
        return  # 不回覆其他訊息

    line_bot_api.reply_message(
        event.reply_token,
        reply
    )


if __name__ == "__main__":
    app.run(port=5000, debug=True)
