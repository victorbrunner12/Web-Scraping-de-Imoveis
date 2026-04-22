from imovelweb.scraping_data_imovelweb import ImovelwebClass
from viva_real.scraping_data_viva_real import VivaRealZapImoveisClass
from quinto_andar.scraping_data_quinto_andar import QuintoAndarClass
from database.sqlite_save import create_database, sqlite_writer


import asyncio

async def main():
    # Criando o banco de dados antes de começar os scrapings
    create_database()

    queue = asyncio.Queue(maxsize=5000)

    writer_task = asyncio.create_task(sqlite_writer(queue))

    scraper_tasks = [
        asyncio.create_task(VivaRealZapImoveisClass(queue).main_scraping_viva_real_zap_imoveis()),
        asyncio.create_task(QuintoAndarClass(queue).main_scraping_quinto_andar()),
    ]

    await asyncio.gather(*scraper_tasks)

    # sinaliza fim da escrita
    await queue.put(None)

    await writer_task

if __name__ == "__main__":
    asyncio.run(main())


# # Criando o banco de dados antes de começar os scrapings
# create_database()
#
# # Scraping of Viva Real and data
# VivaRealZapImoveisClass().main_scraping_viva_real_zap_imoveis()
#
# # Scraping of Quinto andar data
# QuintoAndarClass().main_scraping_quinto_andar()
