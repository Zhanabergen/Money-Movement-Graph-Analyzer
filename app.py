from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
import networkx as nx
import numpy as np
from datetime import datetime, timedelta
import random
import uuid

app = FastAPI(
    title="Money Movement Graph API",
    description="API для анализа графа денежных потоков с использованием GNN",
    version="1.0.0"
)

# Настройка CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Глобальные переменные
GLOBAL_GRAPH = None
TRANSACTION_HISTORY = []
NODE_TYPES = ['individual', 'bank', 'company', 'crypto_wallet', 'offshore']

# Модели данных
class TransactionRequest(BaseModel):
    source: str
    target: str
    amount: float
    timestamp: Optional[str] = None
    category: str = "transfer"
    currency: str = "USD"

# Генерация начальных данных
def initialize_graph():
    """Инициализация графа с тестовыми данными"""
    global GLOBAL_GRAPH, TRANSACTION_HISTORY
    
    G = nx.DiGraph()
    TRANSACTION_HISTORY.clear()
    
    # Создаем 50 узлов
    for i in range(50):
        node_type = random.choice(NODE_TYPES)
        node_id = f"node_{i}"
        
        params = {
            'individual': {'risk': 0.3, 'balance': random.randint(1000, 100000)},
            'bank': {'risk': 0.1, 'balance': random.randint(100000, 10000000)},
            'company': {'risk': 0.2, 'balance': random.randint(50000, 5000000)},
            'crypto_wallet': {'risk': 0.7, 'balance': random.randint(10000, 1000000)},
            'offshore': {'risk': 0.9, 'balance': random.randint(100000, 5000000)}
        }
        
        G.add_node(node_id,
                  type=node_type,
                  risk_score=params[node_type]['risk'] + random.uniform(-0.15, 0.15),
                  balance=params[node_type]['balance'],
                  country=random.choice(['US', 'UK', 'DE', 'CH', 'CY', 'VG', 'RU', 'CN']),
                  is_suspicious=random.random() < 0.1,
                  created_at=datetime.now().isoformat())
    
    # Создаем 200 транзакций
    start_date = datetime(2024, 1, 1)
    categories = ['wire_transfer', 'card_payment', 'crypto_exchange', 
                  'cash_withdrawal', 'loan_payment', 'investment', 'salary']
    
    for _ in range(200):
        source = f"node_{random.randint(0, 49)}"
        target = f"node_{random.randint(0, 49)}"
        
        if source == target:
            continue
        
        source_type = G.nodes[source]['type']
        target_type = G.nodes[target]['type']
        
        amount_ranges = {
            ('individual', 'individual'): (100, 5000),
            ('bank', 'bank'): (10000, 100000),
            ('company', 'company'): (5000, 50000),
            ('crypto_wallet', 'crypto_wallet'): (1000, 10000),
            ('offshore', 'offshore'): (50000, 500000)
        }
        
        key = (source_type, target_type)
        min_amt, max_amt = amount_ranges.get(key, (100, 10000))
        amount = random.randint(min_amt, max_amt)
        
        base_risk = (G.nodes[source]['risk_score'] + G.nodes[target]['risk_score']) / 2
        amount_risk = min(amount / 100000, 0.5)
        type_risk = 0.3 if 'crypto' in source_type or 'crypto' in target_type else 0
        type_risk += 0.4 if 'offshore' in source_type or 'offshore' in target_type else 0
        
        total_risk = min(base_risk + amount_risk + type_risk + random.uniform(-0.1, 0.1), 1.0)
        
        transaction_id = str(uuid.uuid4())[:8]
        timestamp = start_date + timedelta(days=random.randint(0, 90),
                                          hours=random.randint(0, 23))
        
        transaction_data = {
            'id': transaction_id,
            'source': source,
            'target': target,
            'amount': float(amount),
            'timestamp': timestamp.isoformat(),
            'category': random.choice(categories),
            'currency': random.choice(['USD', 'EUR', 'GBP', 'BTC', 'ETH']),
            'risk_score': float(total_risk),
            'is_flagged': total_risk > 0.8,
            'description': f"{source_type} to {target_type} transfer",
            'is_synthetic': True
        }
        
        G.add_edge(source, target, **transaction_data)
        TRANSACTION_HISTORY.append(transaction_data)
    
    GLOBAL_GRAPH = G
    print(f"✓ Граф инициализирован: {G.number_of_nodes()} узлов, {G.number_of_edges()} транзакций")

# Инициализация при старте
initialize_graph()

# API endpoints
@app.get("/")
async def root():
    return {
        "message": "Money Movement Graph API",
        "version": "1.0.0",
        "status": "running"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "graph_initialized": GLOBAL_GRAPH is not None,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/graph")
async def get_graph():
    if GLOBAL_GRAPH is None:
        raise HTTPException(status_code=500, detail="Граф не инициализирован")
    
    nodes = []
    for node_id in GLOBAL_GRAPH.nodes():
        node_data = GLOBAL_GRAPH.nodes[node_id].copy()
        nodes.append({
            "id": node_id,
            **node_data
        })
    
    links = []
    for source, target, data in GLOBAL_GRAPH.edges(data=True):
        links.append({
            "source": source,
            "target": target,
            **data
        })
    
    return {
        "nodes": nodes,
        "links": links,
        "metadata": {
            "total_nodes": len(nodes),
            "total_links": len(links),
            "generated_at": datetime.now().isoformat()
        }
    }

@app.get("/api/graph/node/{node_id}")
async def get_node_info(node_id: str):
    if GLOBAL_GRAPH is None or node_id not in GLOBAL_GRAPH.nodes():
        raise HTTPException(status_code=404, detail=f"Узел {node_id} не найден")
    
    node_data = GLOBAL_GRAPH.nodes[node_id]
    
    in_transactions = []
    out_transactions = []
    
    for source, target, data in GLOBAL_GRAPH.edges(data=True):
        if source == node_id:
            out_data = data.copy()
            out_data['target'] = target
            if 'source' in out_data:
                del out_data['source']
            out_transactions.append(out_data)
        elif target == node_id:
            in_data = data.copy()
            in_data['source'] = source
            if 'target' in in_data:
                del in_data['target']
            in_transactions.append(in_data)
    
    total_in = sum(float(t.get('amount', 0)) for t in in_transactions)
    total_out = sum(float(t.get('amount', 0)) for t in out_transactions)
    
    return {
        "node": node_data,
        "transactions": {
            "incoming": {
                "count": len(in_transactions),
                "total_amount": float(total_in),
                "transactions": in_transactions[-5:]
            },
            "outgoing": {
                "count": len(out_transactions),
                "total_amount": float(total_out),
                "transactions": out_transactions[-5:]
            }
        }
    }

@app.post("/api/transaction")
async def add_transaction(transaction: TransactionRequest):
    global GLOBAL_GRAPH, TRANSACTION_HISTORY
    
    if GLOBAL_GRAPH is None:
        raise HTTPException(status_code=500, detail="Граф не инициализирован")
    
    if transaction.source not in GLOBAL_GRAPH.nodes():
        raise HTTPException(status_code=400, detail=f"Узел-отправитель {transaction.source} не найден")
    if transaction.target not in GLOBAL_GRAPH.nodes():
        raise HTTPException(status_code=400, detail=f"Узел-получатель {transaction.target} не найден")
    
    source_balance = GLOBAL_GRAPH.nodes[transaction.source].get('balance', 0)
    if source_balance < transaction.amount:
        raise HTTPException(status_code=400, 
                          detail=f"Недостаточно средств: доступно ${source_balance:,.2f}, требуется ${transaction.amount:,.2f}")
    
    source_risk = GLOBAL_GRAPH.nodes[transaction.source].get('risk_score', 0.3)
    target_risk = GLOBAL_GRAPH.nodes[transaction.target].get('risk_score', 0.3)
    base_risk = (source_risk + target_risk) / 2
    
    amount_risk = min(transaction.amount / 50000, 0.4)
    crypto_risk = 0.2 if 'crypto' in transaction.category.lower() else 0
    offshore_risk = 0.3 if ('offshore' in GLOBAL_GRAPH.nodes[transaction.source].get('type', '') or 
                           'offshore' in GLOBAL_GRAPH.nodes[transaction.target].get('type', '')) else 0
    
    random_factor = random.uniform(-0.05, 0.05)
    total_risk = min(base_risk + amount_risk + crypto_risk + offshore_risk + random_factor, 1.0)
    
    transaction_id = str(uuid.uuid4())[:8]
    timestamp = transaction.timestamp or datetime.now().isoformat()
    
    transaction_data = {
        'id': transaction_id,
        'source': transaction.source,
        'target': transaction.target,
        'amount': float(transaction.amount),
        'timestamp': timestamp,
        'category': transaction.category,
        'currency': transaction.currency,
        'risk_score': float(total_risk),
        'is_flagged': total_risk > 0.7,
        'description': f"Manual transfer: {transaction.source} → {transaction.target}",
        'created_at': datetime.now().isoformat(),
        'is_synthetic': False
    }
    
    GLOBAL_GRAPH.add_edge(transaction.source, transaction.target, **transaction_data)
    TRANSACTION_HISTORY.append(transaction_data)
    
    GLOBAL_GRAPH.nodes[transaction.source]['balance'] = float(source_balance - transaction.amount)
    GLOBAL_GRAPH.nodes[transaction.target]['balance'] = float(
        GLOBAL_GRAPH.nodes[transaction.target].get('balance', 0) + transaction.amount
    )
    
    return {
        "message": "Транзакция успешно добавлена",
        "transaction": transaction_data,
        "risk_assessment": {
            "score": float(total_risk),
            "level": "HIGH" if total_risk > 0.7 else "MEDIUM" if total_risk > 0.4 else "LOW"
        }
    }

@app.get("/api/analytics")
async def get_analytics():
    if GLOBAL_GRAPH is None:
        raise HTTPException(status_code=500, detail="Граф не инициализирован")
    
    edges_data = list(GLOBAL_GRAPH.edges(data=True))
    total_amount = sum(data.get('amount', 0) for _, _, data in edges_data)
    avg_amount = total_amount / len(edges_data) if edges_data else 0
    
    type_distribution = {}
    for node in GLOBAL_GRAPH.nodes():
        node_type = GLOBAL_GRAPH.nodes[node].get('type', 'unknown')
        type_distribution[node_type] = type_distribution.get(node_type, 0) + 1
    
    risk_scores = [data.get('risk_score', 0) for _, _, data in edges_data]
    high_risk_edges = [data for _, _, data in edges_data if data.get('risk_score', 0) > 0.7]
    
    suspicious_nodes = [node for node in GLOBAL_GRAPH.nodes() 
                       if GLOBAL_GRAPH.nodes[node].get('is_suspicious', False)]
    
    return {
        "basic_stats": {
            "total_nodes": GLOBAL_GRAPH.number_of_nodes(),
            "total_transactions": GLOBAL_GRAPH.number_of_edges(),
            "total_volume": float(total_amount),
            "avg_transaction": float(avg_amount)
        },
        "risk_analysis": {
            "avg_risk": float(np.mean(risk_scores)) if risk_scores else 0,
            "high_risk_transactions": len(high_risk_edges),
            "suspicious_nodes": len(suspicious_nodes)
        },
        "network_analysis": {
            "node_types": type_distribution,
            "density": float(nx.density(GLOBAL_GRAPH))
        }
    }

@app.get("/api/anomalies")
async def detect_anomalies(threshold: float = 0.7):
    if GLOBAL_GRAPH is None:
        raise HTTPException(status_code=500, detail="Граф не инициализирован")
    
    anomalies = []
    edges_data = list(GLOBAL_GRAPH.edges(data=True))
    
    for source, target, data in edges_data:
        risk_score = data.get('risk_score', 0)
        
        if risk_score > threshold:
            anomalies.append({
                "id": data.get('id', 'unknown'),
                "source": source,
                "target": target,
                "amount": float(data.get('amount', 0)),
                "risk_score": float(risk_score),
                "timestamp": data.get('timestamp', ''),
                "category": data.get('category', 'unknown'),
                "reason": "Высокий уровень риска",
                "severity": "КРИТИЧЕСКИЙ" if risk_score > 0.9 else "ВЫСОКИЙ" if risk_score > 0.7 else "СРЕДНИЙ"
            })
    
    anomalies.sort(key=lambda x: x.get('risk_score', 0), reverse=True)
    
    return {
        "anomalies": anomalies[:20],
        "total_checked": len(edges_data),
        "anomalies_found": len(anomalies),
        "detection_threshold": float(threshold)
    }

@app.post("/api/reset")
async def reset_graph():
    global GLOBAL_GRAPH, TRANSACTION_HISTORY
    initialize_graph()
    
    return {
        "message": "Граф успешно сброшен",
        "nodes": GLOBAL_GRAPH.number_of_nodes() if GLOBAL_GRAPH else 0,
        "transactions": GLOBAL_GRAPH.number_of_edges() if GLOBAL_GRAPH else 0
    }

if __name__ == "__main__":
    import uvicorn
    print("=" * 60)
    print("🚀 Money Movement Graph API запускается...")
    print("🌐 Сервер доступен по адресу: http://localhost:8000")
    print("📚 Документация: http://localhost:8000/docs")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)