import requests
from pymongo import MongoClient
from datetime import datetime
from dotenv import load_dotenv
import time
import os

# ⬇️ Carregar .env
# ⬇️ Carrega variáveis de ambiente
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("MONGO_DB_NAME")
COLLECTION = os.getenv("MONGO_COLLECTION")

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:3001")

# ✅ Lista de links de grupos
GRUPOS = [
    "https://chat.whatsapp.com/AzsdmQpWVPwLXiQhUqaDBk",
    "https://chat.whatsapp.com/LyP8OfOvG2nKpnv1BTzIB7",
]


# 📌 Extrai invite code do link
def extract_invite_code(link: str) -> str:
    return link.strip().split("/")[-1]


# ✉️ Entra no grupo via backend (que usa Baileys)
def entrar_no_grupo(link: str) -> str:
    url = f"{BACKEND_URL}/api/entrar-grupo"
    payload = {"link": link}

    res = requests.post(url, json=payload)
    res.raise_for_status()
    data = res.json()

    return data["groupId"]


# 👥 Busca os participantes do grupo
def get_participants(group_jid: str) -> list[dict]:
    url = f"{BACKEND_URL}/group/participants"
    params = {"groupJid": group_jid}

    time.sleep(5)  # espera garantir entrada

    res = requests.get(url, params=params)
    res.raise_for_status()
    data = res.json()

    participantes = data.get("participants", [])
    return [
        {"numero": p["id"].split("@")[0], "nome": p.get("admin", "")}
        for p in participantes
    ]


# 💾 Salva no MongoDB
def salvar_no_mongo(link: str, group_jid: str, membros: list):
    now = datetime.utcnow().isoformat() + "Z"
    doc_id = f"entragrupo:{extract_invite_code(link)}"

    doc = {
        "_id": doc_id,
        "createdAt": now,
        "updatedAt": now,
        "groupJid": group_jid,
        "link": link,
        "numeros": membros,
    }

    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    leads = db[COLLECTION]
    leads.update_one({"_id": doc_id}, {"$set": doc}, upsert=True)

    print(f"✅ Salvo com sucesso: {doc_id} ({len(membros)} membros)")


# 🚀 Main
def main():
    for link in GRUPOS:
        try:
            invite_code = extract_invite_code(link)
            print(f"🔗 Processando grupo com código: {invite_code}")

            group_jid = entrar_no_grupo(link)
            print(f"✅ Entrou no grupo: {group_jid}")

            membros = get_participants(group_jid)
            print(f"👥 {len(membros)} membros encontrados")

            salvar_no_mongo(link, group_jid, membros)

        except Exception as e:
            print(f"❌ Erro ao processar o grupo {link}: {e}")


if __name__ == "__main__":
    main()
