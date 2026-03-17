import aiohttp

async def get_kurs_rm_idr():
    url = "https://open.er-api.com/v6/latest/MYR"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                if response.status == 200:
                    data = await response.json()
                    return data['rates']['IDR']
    except:
        pass
    return 4329.10