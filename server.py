import threading
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
import uvicorn
import os
from datetime import datetime

trava_pedidos = threading.Lock()



def listar_mensagens(canal: str = "suporte", pedido_id: str = "", usuario: str = ""):
    with trava_mensagens:
        if canal == "pedido":
            filtradas = [
                m for m in mensagens_sistema
                if m.get("canal") == "pedido" and str(m.get("pedido_id", "")) == str(pedido_id)
            ]
        else:
            filtradas = [
                m for m in mensagens_sistema
                if m.get("canal") == "suporte" and (
                    not usuario
                    or str(m.get("remetente", "")).lower() == str(usuario).lower()
                    or str(m.get("destinatario", "")).lower() == str(usuario).lower()
                    or str(m.get("destinatario", "")).lower() == "admin"
                )
            ]
        return {"mensagens": filtradas[-100:]}

@app.post("/api/mensagens")
async def enviar_mensagem(request):
    global mensagens_contador
    try:
        dados = await request.json()
    except Exception:
        dados = {}

    texto = str(dados.get("texto", "")).strip()
    if not texto:
        return {"ok": False, "erro": "Mensagem vazia"}

    canal = str(dados.get("canal", "suporte")).strip().lower()
    remetente = str(dados.get("remetente", "motoboy")).strip()
    papel = str(dados.get("papel", "motoboy")).strip().lower()
    destinatario = str(dados.get("destinatario", "admin" if canal == "suporte" else "comerciante")).strip()
    pedido_id = str(dados.get("pedido_id", "")).strip()

    with trava_mensagens:
        item = {
            "id": mensagens_contador,
            "canal": canal,
            "pedido_id": pedido_id,
            "remetente": remetente,
            "papel": papel,
            "destinatario": destinatario,
            "texto": texto,
        }
        mensagens_contador += 1
        mensagens_sistema.append(item)

    return {"ok": True, "mensagem": item}


app = FastAPI()

@app.get("/", response_class=HTMLResponse)
def ler_index():
    if os.path.exists("index.html"):
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Início</h1>"

@app.get("/central_do_comerciante", response_class=HTMLResponse)
def ler_central_comerciante():
    if os.path.exists("central_do_comerciante.html"):
        with open("central_do_comerciante.html", "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Central do Comerciante</h1>"

@app.get("/motoboy_parceiro", response_class=HTMLResponse)
def ler_motoboy_parceiro():
    if os.path.exists("motoboy_parceiro.html"):
        with open("motoboy_parceiro.html", "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Motoboy Parceiro</h1>"

@app.get("/administrador", response_class=HTMLResponse)
def ler_administrador():
    if os.path.exists("administrador.html"):
        with open("administrador.html", "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>Administrador</h1>"

@app.post("/api/login/comercio")
async def api_login_comercio(request: Request):
    dados = await request.json()
    chave = str(dados.get("utilizador", "")).strip().lower()
    senha = str(dados.get("senha", "")).strip()
    if chave in comercios_ativos and comercios_ativos[chave]["senha"] == senha:
        com = comercios_ativos[chave]
        return {
            "sucesso": True,
            "comercio": {
                "id": com["id"],
                "nome": com["nome"],
                "valor_devido": round(float(com.get("valor_devido", 0.0)), 2)
            }
        }
    raise HTTPException(status_code=400, detail="Credenciais inválidas")

@app.post("/api/login/motoboy")
async def api_login_motoboy(request: Request):
    dados = await request.json()
    chave = str(dados.get("utilizador", "")).strip().lower()
    senha = str(dados.get("senha", "")).strip()
    if chave in motoboys_ativos and str(motoboys_ativos[chave].get("senha", "123")) == senha:
        mb = motoboys_ativos[chave]
        return {
            "sucesso": True,
            "motoboy": {
                "id": mb["id"],
                "nome": mb["nome"],
                "online": mb["online"],
                "lat": mb["lat"],
                "lng": mb["lng"],
                "placa": mb.get("placa", ""),
                "marca": mb.get("marca", ""),
                "modelo": mb.get("modelo", ""),
                "valor_devido": round(float(mb.get("valor_devido", 0.0)), 2)
            }
        }
    raise HTTPException(status_code=400, detail="Credenciais inválidas")

@app.post("/api/login/admin")
async def api_login_admin(request: Request):
    dados = await request.json()
    utilizador = str(dados.get("utilizador", "")).strip().lower()
    senha = str(dados.get("senha", "")).strip()
    if utilizador == admin_config["utilizador"] and senha == admin_config["senha"]:
        return {"sucesso": True, "admin": {"nome": admin_config["nome"]}}
    raise HTTPException(status_code=400, detail="Credenciais inválidas")

@app.post("/api/admin/senha/alterar")
async def api_alterar_senha_admin(request: Request):
    dados = await request.json()
    senha_atual = str(dados.get("senha_atual", "")).strip()
    nova_senha = str(dados.get("nova_senha", "")).strip()

    if not senha_atual or not nova_senha:
        raise HTTPException(status_code=400, detail="Preencha a senha atual e a nova senha.")
    if senha_atual != admin_config["senha"]:
        raise HTTPException(status_code=400, detail="Senha atual incorreta.")
    if len(nova_senha) < 3:
        raise HTTPException(status_code=400, detail="A nova senha deve ter pelo menos 3 caracteres.")

    admin_config["senha"] = nova_senha
    logs_eventos.insert(0, {
        "hora": datetime.now().strftime("%H:%M:%S"),
        "msg": "🔐 Senha do Administrador alterada com sucesso."
    })
    return {"sucesso": True, "mensagem": "Senha do administrador atualizada!"}

@app.post("/api/entregas")
async def api_criar_entrega(request: Request):
    dados = await request.json()
    agora = datetime.now()
    novo_id = len(pedidos_sistema) + 1
    com_retorno = bool(dados.get("com_retorno", False))
    novo_pedido = {
        "id": novo_id,
        "comercio": dados.get("comercio", "Comércio"),
        "cliente": dados.get("cliente", "Cliente"),
        "endereco_entrega": dados.get("endereco_entrega", "Endereço"),
        "descricao": dados.get("descricao", "Pedido"),
        "valor": dados.get("valor", "10,00"),
        "com_retorno": com_retorno,
        "status": "Aguardando Motoboy",
        "motoboy": None,
        "motoboy_telefone": None,
        "data": agora.strftime("%d/%m/%Y"),
        "hora": agora.strftime("%H:%M:%S"),
        "criado_em_iso": agora.isoformat(),
        "aceito_em_iso": None,
        "concluido_em_iso": None,
        "taxa_contabilizada": False
    }
    pedidos_sistema.insert(0, novo_pedido)
    tag_retorno = " [COM RETORNO - Maquininha]" if com_retorno else ""
    logs_eventos.insert(0, {
        "hora": agora.strftime("%H:%M:%S"),
        "msg": f"📦 Pedido #{novo_id} criado por {novo_pedido['comercio']}{tag_retorno}."
    })
    return {"sucesso": True, "pedido": novo_pedido}

@app.get("/api/entregas")
def api_listar_entregas():
    return {"pedidos": pedidos_sistema}

@app.post("/api/entregas/aceitar")
async def api_aceitar_entrega(request: Request):
    with trava_pedidos:
        try:
            dados = await request.json()
        except:
            dados = {}

    pedido_id = dados.get("pedido_id") or dados.get("id")
    motoboy_id = dados.get("motoboy_id") or dados.get("motoboy_nome") or "motoboy"
    if not pedido_id:
        raise HTTPException(status_code=400, detail="ID em falta")

    chave_mb = _encontrar_chave_motoboy(motoboy_id) or "motoboy"
    motoboy_nome = "Marquinhos"
    motoboy_telefone = "(47) 99999-1111"

    if chave_mb in motoboys_ativos:
        motoboy_nome = motoboys_ativos[chave_mb]["nome"]
        motoboy_telefone = motoboys_ativos[chave_mb].get("telefone", "(47) 99999-1111")
        motoboys_ativos[chave_mb]["status"] = f"Em Entrega (#{pedido_id})"

    agora = datetime.now()
    for p in pedidos_sistema:
        if p["id"] == int(pedido_id):
            p["status"] = "Em Entrega"
            p["motoboy"] = motoboy_nome
            p["motoboy_telefone"] = motoboy_telefone
            if not p.get("aceito_em_iso"):
                p["aceito_em_iso"] = agora.isoformat()
            logs_eventos.insert(0, {"hora": agora.strftime("%H:%M:%S"), "msg": f"🏍️ {motoboy_nome} saiu em rota no pedido #{pedido_id}."})
            return {"sucesso": True, "pedido": p}

    raise HTTPException(status_code=404, detail="Pedido não encontrado")

@app.post("/api/entregas/concluir")
async def api_concluir_entrega(request: Request):
    try:
        dados = await request.json()
    except:
        dados = {}
    pedido_id = dados.get("pedido_id") or dados.get("id")
    agora = datetime.now()
    for p in pedidos_sistema:
        if p["id"] == int(pedido_id):
            p["status"] = "Entregue"
            p["concluido_em_iso"] = agora.isoformat()

            if not p.get("taxa_contabilizada"):
                p["taxa_contabilizada"] = True

                chave_com = _encontrar_chave_comercio(p.get("comercio"))
                if chave_com and chave_com in comercios_ativos:
                    comercios_ativos[chave_com]["valor_devido"] = round(
                        float(comercios_ativos[chave_com].get("valor_devido", 0.0)) + TAXA_COMERCIO_ROTA, 2
                    )

                chave_mb = _encontrar_chave_motoboy(p.get("motoboy"))
                if chave_mb and chave_mb in motoboys_ativos:
                    motoboys_ativos[chave_mb]["valor_devido"] = round(
                        float(motoboys_ativos[chave_mb].get("valor_devido", 0.0)) + TAXA_MOTOBOY_ROTA, 2
                    )

            for mb in motoboys_ativos.values():
                if mb["nome"] == p["motoboy"] and mb["online"]:
                    mb["status"] = "Disponível"
            logs_eventos.insert(0, {
                "hora": agora.strftime("%H:%M:%S"),
                "msg": f"✅ Pedido #{pedido_id} concluído (+R$ {TAXA_COMERCIO_ROTA:.2f} comércio / +R$ {TAXA_MOTOBOY_ROTA:.2f} motoboy)."
            })
            return {"sucesso": True}
    raise HTTPException(status_code=404, detail="Pedido não encontrado")

@app.post("/api/motoboy/localizacao")
async def api_atualizar_localizacao(request: Request):
    try:
        loc = await request.json()
    except:
        loc = {}
    ident = loc.get("utilizador") or loc.get("motoboy_id") or loc.get("nome") or "motoboy"
    lat = loc.get("lat")
    lng = loc.get("lng")
    online = loc.get("online", False)

    chave = _encontrar_chave_motoboy(ident)
    if chave and chave in motoboys_ativos:
        if lat is not None and lng is not None:
            motoboys_ativos[chave]["lat"] = float(lat)
            motoboys_ativos[chave]["lng"] = float(lng)
        motoboys_ativos[chave]["online"] = bool(online)
        if online and "Em Entrega" not in motoboys_ativos[chave]["status"]:
            motoboys_ativos[chave]["status"] = "Disponível"
        elif not online:
            motoboys_ativos[chave]["status"] = "Offline"
        logs_eventos.insert(0, {
            "hora": datetime.now().strftime("%H:%M:%S"),
            "msg": f"📍 GPS {motoboys_ativos[chave]['nome']}: {motoboys_ativos[chave]['lat']:.5f}, {motoboys_ativos[chave]['lng']:.5f} ({'Online' if online else 'Offline'})"
        })
    return {"sucesso": True, "motoboys": list(motoboys_ativos.values())}


@app.get("/api/zonas-quentes")
def api_zonas_quentes():
    contagem = {}
    for p in pedidos_sistema:
        lat = p.get("lat")
        lng = p.get("lng")
        if lat is None or lng is None:
            # Se o pedido nao tiver GPS salvo, gera uma coordenada aproximada estavel pelo endereco
            chave_txt = str(p.get("endereco_entrega") or p.get("comercio") or "centro").strip().lower()
            h = sum(ord(c) * (i + 1) for i, c in enumerate(chave_txt))
            lat = -26.1180 + ((h % 120) - 60) * 0.00025
            lng = -48.6130 + (((h // 10) % 120) - 60) * 0.00025
        else:
            lat = float(lat)
            lng = float(lng)

        # Agrupa pontos proximos em blocos
        chave = (round(lat, 3), round(lng, 3))
        if chave not in contagem:
            contagem[chave] = {"lat": chave[0], "lng": chave[1], "qtd": 0, "local": p.get("endereco_entrega", "Região")}
        contagem[chave]["qtd"] += 1

    return {"zonas": list(contagem.values())}

@app.get("/api/motoboys/localizacoes")
def api_listar_localizacoes_motoboys():
    return {"motoboys": list(motoboys_ativos.values())}

@app.get("/api/comercios/status")
def api_listar_comercios_status():
    return {"comercios": list(comercios_ativos.values())}

@app.get("/api/admin/tempo-real")
def api_admin_tempo_real():
    return {
        "motoboys": list(motoboys_ativos.values()),
        "comercios": list(comercios_ativos.values()),
        "pedidos": pedidos_sistema,
        "logs": logs_eventos[:30]
    }

@app.post("/api/admin/motoboy/salvar")
async def salvar_motoboy(request: Request):
    dados = await request.json()
    m_id = dados.get("id")
    m_nome = dados.get("nome")
    m_senha = dados.get("senha", "123")
    m_tel = dados.get("telefone", "")
    m_placa = dados.get("placa", "")
    m_marca = dados.get("marca", "")
    m_modelo = dados.get("modelo", "")
    if not m_id or not m_nome:
        raise HTTPException(status_code=400, detail="Dados incompletos")
    chave = m_id.strip().lower()
    estado_atual = motoboys_ativos.get(chave, {})
    motoboys_ativos[chave] = {
        "id": chave,
        "nome": m_nome,
        "senha": m_senha,
        "lat": estado_atual.get("lat", -26.1180),
        "lng": estado_atual.get("lng", -48.6130),
        "status": estado_atual.get("status", "Offline"),
        "online": estado_atual.get("online", False),
        "telefone": m_tel,
        "placa": m_placa,
        "marca": m_marca,
        "modelo": m_modelo,
        "valor_devido": float(estado_atual.get("valor_devido", 0.0))
    }
    logs_eventos.insert(0, {"hora": datetime.now().strftime("%H:%M:%S"), "msg": f"👤 Motoboy {m_nome} ({m_marca} {m_modelo} - {m_placa}) salvo."})
    return {"sucesso": True}

@app.post("/api/admin/motoboy/excluir")
async def excluir_motoboy(request: Request):
    dados = await request.json()
    chave = str(dados.get("id", "")).strip().lower()
    if chave not in motoboys_ativos:
        raise HTTPException(status_code=404, detail="Motoboy não encontrado")
    nome = motoboys_ativos[chave]["nome"]
    del motoboys_ativos[chave]
    logs_eventos.insert(0, {"hora": datetime.now().strftime("%H:%M:%S"), "msg": f"🗑️ Motoboy {nome} ({chave}) excluído."})
    return {"sucesso": True}

@app.post("/api/admin/motoboy/valor-devido")
async def alterar_valor_devido_motoboy(request: Request):
    dados = await request.json()
    chave = _encontrar_chave_motoboy(dados.get("id"))
    if not chave or chave not in motoboys_ativos:
        raise HTTPException(status_code=404, detail="Motoboy não encontrado")
    try:
        novo_valor = round(float(str(dados.get("valor_devido", 0)).replace(",", ".")), 2)
    except:
        raise HTTPException(status_code=400, detail="Valor inválido")
    motoboys_ativos[chave]["valor_devido"] = max(0.0, novo_valor)
    logs_eventos.insert(0, {
        "hora": datetime.now().strftime("%H:%M:%S"),
        "msg": f"💰 Valor devido do motoboy {motoboys_ativos[chave]['nome']} alterado para R$ {motoboys_ativos[chave]['valor_devido']:.2f}."
    })
    return {"sucesso": True, "valor_devido": motoboys_ativos[chave]["valor_devido"]}

@app.post("/api/admin/comercio/salvar")
async def salvar_comercio(request: Request):
    dados = await request.json()
    c_id = dados.get("id")
    c_nome = dados.get("nome")
    c_senha = dados.get("senha", "123")
    c_end = dados.get("endereco", "Rua Central")
    c_tel = dados.get("telefone", "")
    if not c_id or not c_nome:
        raise HTTPException(status_code=400, detail="Dados incompletos")
    chave = c_id.strip().lower()
    estado_atual = comercios_ativos.get(chave, {})
    comercios_ativos[chave] = {
        "id": chave,
        "nome": c_nome,
        "senha": c_senha,
        "endereco": c_end,
        "telefone": c_tel,
        "valor_devido": float(estado_atual.get("valor_devido", 0.0))
    }
    logs_eventos.insert(0, {"hora": datetime.now().strftime("%H:%M:%S"), "msg": f"🏪 Comércio {c_nome} cadastrado/atualizado."})
    return {"sucesso": True}

@app.post("/api/admin/comercio/excluir")
async def excluir_comercio(request: Request):
    dados = await request.json()
    chave = str(dados.get("id", "")).strip().lower()
    if chave not in comercios_ativos:
        raise HTTPException(status_code=404, detail="Comércio não encontrado")
    nome = comercios_ativos[chave]["nome"]
    del comercios_ativos[chave]
    logs_eventos.insert(0, {"hora": datetime.now().strftime("%H:%M:%S"), "msg": f"🗑️ Comércio {nome} ({chave}) excluído."})
    return {"sucesso": True}

@app.post("/api/admin/comercio/valor-devido")
async def alterar_valor_devido_comercio(request: Request):
    dados = await request.json()
    chave = _encontrar_chave_comercio(dados.get("id"))
    if not chave or chave not in comercios_ativos:
        raise HTTPException(status_code=404, detail="Comércio não encontrado")
    try:
        novo_valor = round(float(str(dados.get("valor_devido", 0)).replace(",", ".")), 2)
    except:
        raise HTTPException(status_code=400, detail="Valor inválido")
    comercios_ativos[chave]["valor_devido"] = max(0.0, novo_valor)
    logs_eventos.insert(0, {
        "hora": datetime.now().strftime("%H:%M:%S"),
        "msg": f"💰 Valor devido do comércio {comercios_ativos[chave]['nome']} alterado para R$ {comercios_ativos[chave]['valor_devido']:.2f}."
    })
    return {"sucesso": True, "valor_devido": comercios_ativos[chave]["valor_devido"]}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run("server:app", host="0.0.0.0", port=port)


def listar_mensagens(canal: str = "suporte", pedido_id: str = "", usuario: str = ""):
    with trava_mensagens:
        if canal == "pedido":
            filtradas = [
                m for m in mensagens_sistema
                if m.get("canal") == "pedido" and str(m.get("pedido_id", "")) == str(pedido_id)
            ]
        else:
            filtradas = [
                m for m in mensagens_sistema
                if m.get("canal") == "suporte" and (
                    not usuario
                    or str(m.get("remetente", "")).lower() == str(usuario).lower()
                    or str(m.get("destinatario", "")).lower() == str(usuario).lower()
                    or str(m.get("destinatario", "")).lower() == "admin"
                )
            ]
        return {"mensagens": filtradas[-100:]}

@app.post("/api/mensagens")
async def enviar_mensagem(request):
    global mensagens_contador
    try:
        dados = await request.json()
    except Exception:
        dados = {}

    texto = str(dados.get("texto", "")).strip()
    if not texto:
        return {"ok": False, "erro": "Mensagem vazia"}

    canal = str(dados.get("canal", "suporte")).strip().lower()
    remetente = str(dados.get("remetente", "motoboy")).strip()
    papel = str(dados.get("papel", "motoboy")).strip().lower()
    destinatario = str(dados.get("destinatario", "admin" if canal == "suporte" else "comerciante")).strip()
    pedido_id = str(dados.get("pedido_id", "")).strip()

    with trava_mensagens:
        item = {
            "id": mensagens_contador,
            "canal": canal,
            "pedido_id": pedido_id,
            "remetente": remetente,
            "papel": papel,
            "destinatario": destinatario,
            "texto": texto,
        }
        mensagens_contador += 1
        mensagens_sistema.append(item)

    return {"ok": True, "mensagem": item}

mensagens_sistema = []
mensagens_contador = 1
trava_mensagens = threading.Lock()

@app.get("/api/mensagens")
def listar_mensagens(canal: str = "suporte", pedido_id: str = "", usuario: str = ""):
    with trava_mensagens:
        if canal == "pedido":
            filtradas = [
                m for m in mensagens_sistema
                if m.get("canal") == "pedido" and str(m.get("pedido_id", "")) == str(pedido_id)
            ]
        else:
            filtradas = [
                m for m in mensagens_sistema
                if m.get("canal") == "suporte" and (
                    not usuario
                    or str(m.get("remetente", "")).lower() == str(usuario).lower()
                    or str(m.get("destinatario", "")).lower() == str(usuario).lower()
                    or str(m.get("destinatario", "")).lower() == "admin"
                )
            ]
        return {"mensagens": filtradas[-100:]}

@app.post("/api/mensagens")
async def enviar_mensagem(request):
    global mensagens_contador
    try:
        dados = await request.json()
    except Exception:
        dados = {}

    texto = str(dados.get("texto", "")).strip()
    if not texto:
        return {"ok": False, "erro": "Mensagem vazia"}

    canal = str(dados.get("canal", "suporte")).strip().lower()
    remetente = str(dados.get("remetente", "motoboy")).strip()
    papel = str(dados.get("papel", "motoboy")).strip().lower()
    destinatario = str(dados.get("destinatario", "admin" if canal == "suporte" else "comerciante")).strip()
    pedido_id = str(dados.get("pedido_id", "")).strip()

    with trava_mensagens:
        item = {
            "id": mensagens_contador,
            "canal": canal,
            "pedido_id": pedido_id,
            "remetente": remetente,
            "papel": papel,
            "destinatario": destinatario,
            "texto": texto,
        }
        mensagens_contador += 1
        mensagens_sistema.append(item)

    return {"ok": True, "mensagem": item}
