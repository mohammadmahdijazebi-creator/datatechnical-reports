import json, os, re, asyncio
from pathlib import Path
from telethon import TelegramClient
from telethon.sessions import StringSession

async def main():
    state=json.loads(Path('progress.json').read_text()) if Path('progress.json').exists() else {}
    client=TelegramClient(StringSession(os.environ['TG_READ_SESSION']),int(os.environ['TG_API_ID']),os.environ['TG_API_HASH']);await client.connect()
    try:
        if not await client.is_user_authorized():raise ValueError('Read session not authorized; configure locally, not in CI')
        source=os.getenv('SOURCE_CHANNEL') or 'DataTechnical'
        if state.get('active'):
            m=await client.get_messages(source,ids=state['active']['id'])
            if not m or not m.document: raise ValueError('Active source message is unavailable')
        else:
            m=None
            async for post in client.iter_messages(source,min_id=state.get('seen',0)):
                if post.file and re.fullmatch(r'BoorsData(?:[\s_.()-].*)?\.rar',post.file.name or '',re.I):
                    m=post;break
        if not m: print('No new BoorsData post');return
        if m.file.size>400_000_000:raise ValueError('Archive exceeds input size limit')
        await client.download_media(m,file='input.rar');Path('message.id').write_text(str(m.id));print('Downloaded source message',m.id)
    finally:await client.disconnect()
if __name__=='__main__':asyncio.run(main())
