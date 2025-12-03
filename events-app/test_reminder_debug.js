// 在浏览器控制台运行此代码来调试提醒功能
// 打开浏览器，按 F12，粘贴此代码并运行

console.log('=== 提醒功能调试工具 ===\n');

// 1. 检查 Profile ID
const profileId = localStorage.getItem('profile_id');
console.log('1. Profile ID:', profileId);

if (!profileId) {
  console.error('❌ 没有 Profile ID，请先登录');
} else {
  console.log('✅ Profile ID 存在');
  
  // 2. 获取提醒列表
  fetch(`http://localhost:8000/profiles/${profileId}/reminders`)
    .then(r => r.json())
    .then(reminders => {
      console.log('\n2. 提醒列表:');
      console.log(`   找到 ${reminders.length} 个提醒`);
      
      const now = new Date();
      console.log(`   当前时间: ${now.toLocaleString()}`);
      
      reminders.forEach((reminder, index) => {
        console.log(`\n   提醒 ${index + 1}:`);
        console.log(`   - Event ID: ${reminder.event_id}`);
        console.log(`   - 提前时间: ${reminder.reminder_minutes} 分钟`);
        console.log(`   - 已通知: ${reminder.notified ? '是' : '否'}`);
      });
      
      // 3. 获取事件详情
      const activeReminders = reminders.filter(r => !r.notified);
      console.log(`\n3. 未通知的提醒: ${activeReminders.length} 个`);
      
      if (activeReminders.length === 0) {
        console.log('   ⚠️  所有提醒都已通知，创建新的提醒来测试');
        return;
      }
      
      const eventIds = activeReminders.map(r => r.event_id);
      return fetch(`http://localhost:8000/events/batch?event_ids=${eventIds.join(',')}`)
        .then(r => r.json())
        .then(events => {
          console.log(`\n4. 事件详情: ${events.length} 个`);
          
          events.forEach((event, index) => {
            const reminder = activeReminders.find(r => r.event_id === event.id);
            if (!reminder) return;
            
            const eventStart = new Date(event.start_at);
            const reminderTime = new Date(eventStart.getTime() - reminder.reminder_minutes * 60 * 1000);
            const timeDiff = now.getTime() - reminderTime.getTime();
            const minutesDiff = Math.round(timeDiff / 60000);
            
            console.log(`\n   事件 ${index + 1}: ${event.title}`);
            console.log(`   - 开始时间: ${eventStart.toLocaleString()}`);
            console.log(`   - 提醒时间: ${reminderTime.toLocaleString()}`);
            console.log(`   - 时间差: ${minutesDiff} 分钟 ${minutesDiff >= 0 ? '(已过提醒时间)' : '(还未到)'}`);
            
            if (minutesDiff >= 0 && minutesDiff < 2) {
              console.log('   ✅ 这个提醒应该触发！');
              
              // 手动触发通知
              console.log('   正在手动触发通知...');
              
              const timeStr = eventStart.toLocaleString('en-US', {
                weekday: 'short',
                month: 'short',
                day: 'numeric',
                hour: 'numeric',
                minute: '2-digit',
              });
              
              const venueInfo = event.venue_name || event.city || 'Location TBD';
              
              // 发送浏览器通知
              new Notification(`Event Reminder: ${event.title}`, {
                body: `${event.title} starts in ${reminder.reminder_minutes} minutes (${timeStr})\n${venueInfo}`,
                icon: '/favicon.ico',
                tag: `reminder-${reminder.id}`,
              });
              
              // 显示弹窗
              alert(`🔔 Event Reminder\n\n${event.title}\n\nStarts: ${timeStr}\nLocation: ${venueInfo}`);
              
              console.log('   ✅ 通知和弹窗已触发！');
            } else if (minutesDiff < 0) {
              console.log(`   ⏰ 还需要等待 ${-minutesDiff} 分钟`);
            } else {
              console.log(`   ⏱️  已过提醒时间 ${minutesDiff} 分钟（超过2分钟窗口）`);
            }
          });
          
          console.log('\n=== 调试完成 ===');
        });
    })
    .catch(err => {
      console.error('❌ 错误:', err);
    });
}

console.log('\n提示: 如果没有触发通知，请检查:');
console.log('1. 事件开始时间是否在未来');
console.log('2. 提醒时间是否在当前时间前后2分钟内');
console.log('3. 浏览器通知权限是否已授予');
console.log('4. 页面是否保持打开状态');

