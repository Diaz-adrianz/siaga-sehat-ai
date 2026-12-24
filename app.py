import csv
import json
from pathlib import Path

import streamlit as st

from src.data import load_records, split_records
from src.llm import CachedLLM, OpenAICompatClient, strong_model
from src.ner import NERModel
from src.pipeline import Agent
from src.retrieval import Index
from src.triage import select_fewshot

DISCLAIMER = (
    "Bukan dokter. Teman berpikir sebelum ke fasilitas kesehatan. "
    "Tidak memberi diagnosis, resep, atau dosis. "
    "Jawaban bersumber dari konten edukasi Alodokter yang dikutip dengan tautan."
)


@st.cache_resource
def load_agent() -> Agent:
    records = load_records()
    parts = split_records(records)
    text = {r.id: r.text for r in records}
    excluded = {r.id for r in parts["test"]}
    weak_path = Path("results/triage_weak.jsonl")
    labels = (
        [json.loads(line) for line in weak_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if weak_path.exists()
        else []
    )
    sheet = Path("results/triage_verify.csv")
    if sheet.exists():
        with sheet.open(encoding="utf-8", newline="") as f:
            excluded |= {row["id"] for row in csv.DictReader(f)}
    fewshot = [{**row, "text": text[row["id"]]} for row in select_fewshot(labels, excluded)]
    return Agent(
        NERModel.load(Path("models/ner")),
        Index.load(Path("models/index.npz")),
        CachedLLM(OpenAICompatClient()),
        strong_model(),
        fewshot,
    )


st.set_page_config(page_title="Siaga Sehat — Agen Triage Keluhan Kesehatan")
st.logo("assets/logo.png", size="large")
st.title("Siaga Sehat")
st.caption("Agen Triage Keluhan Kesehatan · Cek urgensi, ambil langkah aman.")

with st.sidebar:
    st.markdown("### Siaga Sehat")
    st.caption("Sari — Sahabat Informasi Kesehatan Anda")
    st.warning(DISCLAIMER)
    st.markdown("**Tingkat urgensi**")
    st.markdown("- **Mandiri**: perawatan di rumah, pantau")
    st.markdown("- **Perlu dokter**: konsultasi dalam waktu dekat")
    st.markdown("- **Darurat**: ke IGD sekarang")
    st.caption("Sumber jawaban: komunitas Alodokter pada dataset. Kunci API tidak disimpan di repo.")

try:
    agent = load_agent()
except Exception as exc:
    st.error(f"Model belum siap: {exc}")
    st.stop()

history = st.session_state.setdefault("history", [])

for msg in history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        payload = msg.get("payload")
        if payload:
            tr = payload["triage"]
            badge = tr["kelas"] or "Tidak dinilai"
            st.markdown(f"**Triase: {badge}** — {tr.get('alasan', '')}")
            if payload["intake"]:
                with st.expander("Data intake"):
                    st.json(payload["intake"])
            jawaban = payload["jawaban"]
            st.markdown(jawaban["teks"])
            if jawaban["sitasi"]:
                st.markdown("Sumber:")
                for s in jawaban["sitasi"]:
                    st.markdown(f"- [{s['nomor']}] {s['url']}")
            if jawaban.get("alasan"):
                st.caption(f"Alasan: {jawaban['alasan']}")
            if payload.get("tindak_lanjut"):
                st.markdown(f"**Pertanyaan lanjutan:** {payload['tindak_lanjut']}")

prompt = st.chat_input("Tulis keluhan Anda di sini...")
if prompt:
    history.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.spinner("Menganalisis keluhan..."):
        result = agent.reply(prompt, history[:-1])
    history.append(
        {
            "role": "assistant",
            "content": result["jawaban"]["teks"],
            "payload": result,
        }
    )
    st.rerun()
