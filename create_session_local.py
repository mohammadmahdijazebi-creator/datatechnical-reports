"""Run only on your own computer, outside the repository."""
import asyncio,getpass,os
from telethon import TelegramClient
from telethon.sessions import StringSession
async def main():
    client=TelegramClient(StringSession(),int(input('API ID: ')),getpass.getpass('API hash: '))
    async with client:
        with os.fdopen(os.open('read-session.secret',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'w') as f:f.write(client.session.save())
    print('Saved locally to read-session.secret. Never commit or share this file.')
if __name__=='__main__':asyncio.run(main())
