#!/bin/bash

# 立即测试 Reminder 功能
# 这个脚本会找到最近的活动并设置一个负数的 reminder（已经过期的提醒时间）
# 这样 reminder 检查器会立即触发通知

PROFILE_ID="98ddc6ba-8c58-48f0-b7ed-6ce3f22d60de"
API_URL="http://localhost:8000"

echo "🧪 Reminder 立即测试工具"
echo "========================"
echo ""

# 获取一个即将开始的活动
EVENT_ID="90e26497-5ee9-45cd-bdde-b519affd376f"  # Dancing With Ice

echo "📍 使用活动: Dancing With Ice"
echo "   Event ID: $EVENT_ID"
echo ""

# 删除旧的 reminder（如果存在）
echo "🗑️  删除旧 reminder..."
curl -s -X DELETE "$API_URL/profiles/$PROFILE_ID/reminders/$EVENT_ID" > /dev/null 2>&1

sleep 1

# 创建一个 10000 分钟前的提醒（这样就会立即触发）
echo "➕ 创建新 reminder (设置为 10000 分钟前，确保立即触发)..."
RESPONSE=$(curl -s -X POST "$API_URL/profiles/$PROFILE_ID/reminders/$EVENT_ID" \
  -H "Content-Type: application/json" \
  -d '{"reminder_minutes": 10000}')

echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""

# 检查 reminder 状态
echo "📋 Reminder 状态:"
curl -s "$API_URL/profiles/$PROFILE_ID/reminders" | python3 -c "
import sys, json
data = json.load(sys.stdin)
for r in data:
    if r['event_id'] == '$EVENT_ID':
        print(f\"  Reminder ID: {r['id']}\"  )
        print(f\"  Minutes before: {r['reminder_minutes']}\")
        print(f\"  Notified: {r['notified']}\")
        print()
"

echo ""
echo "⚠️  注意：前端 reminder 服务每 60 秒检查一次"
echo "   如果窗口中没有检查间隔，reminder 不会触发"
echo ""
echo "🌐 请确保："
echo "   1. 浏览器页面已打开: http://localhost:3000"
echo "   2. 已登录你的账号"
echo "   3. 浏览器通知权限已允许"
echo ""
echo "🔔 等待 reminder 触发..."
echo "   (最多等待 1 分钟，或者刷新页面立即触发检查)"
echo ""
echo "📊 实时监控 reminder 检查:"
echo "   打开浏览器 Console (F12) 查看日志"
echo ""

