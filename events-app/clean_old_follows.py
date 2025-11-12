#!/usr/bin/env python3
"""
Clean up old follow relationships and reset to use the new request system.
"""

import sys
sys.path.insert(0, '/Users/nancy/Team-Jay/events-app/backend')
from sqlalchemy import text
from db import run_sql

def main():
    print('清理旧的关注关系...\n')
    
    # Count existing follows
    result = run_sql(text('SELECT COUNT(*) FROM app.follows'))
    old_count = result.scalar()
    print(f'现有关注关系: {old_count}')
    
    # Count existing requests
    result = run_sql(text('SELECT COUNT(*) FROM app.follow_requests'))
    req_count = result.scalar()
    print(f'现有请求: {req_count}')
    
    choice = input('\n是否要清除所有关注关系? (yes/no): ')
    
    if choice.lower() == 'yes':
        # Delete all follows
        run_sql(text('DELETE FROM app.follows'))
        print('✅ 已删除所有 follows')
        
        # Delete all requests
        run_sql(text('DELETE FROM app.follow_requests'))
        print('✅ 已删除所有 follow_requests')
        
        print('\n✨ 清理完成！现在可以重新测试请求流程。')
    else:
        print('取消操作')

if __name__ == '__main__':
    main()



