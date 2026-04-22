import sqlite3
import pandas as pd

# Ajusta o caminho do seu banco
conn = sqlite3.connect("database/houses.db")

df = pd.read_sql("""
    SELECT website, house_price, area_m2
    FROM properties
    WHERE house_price > 0
    AND area_m2 > 0
""", conn)

# Calcula preço por m²
df['preco_m2'] = df['house_price'] / df['area_m2']

# Estatísticas por plataforma
por_plataforma = df.groupby('website').agg(
    N_Imoveis=('house_price', 'count'),
    Media_Preco=('house_price', 'mean'),
    Mediana_Preco=('house_price', 'median'),
    Desvio_Preco=('house_price', 'std'),
    Media_M2=('preco_m2', 'mean'),
    Mediana_M2=('preco_m2', 'median')
).round(2)

# Linha de total geral
total = pd.DataFrame({
    'N_Imoveis': [df['house_price'].count()],
    'Media_Preco': [df['house_price'].mean().round(2)],
    'Mediana_Preco': [df['house_price'].median().round(2)],
    'Desvio_Preco': [df['house_price'].std().round(2)],
    'Media_M2': [df['preco_m2'].mean().round(2)],
    'Mediana_M2': [df['preco_m2'].median().round(2)]
}, index=['TOTAL'])

resultado = pd.concat([por_plataforma, total])
print(resultado.to_string())

conn.close()