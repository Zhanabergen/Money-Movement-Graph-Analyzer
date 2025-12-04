import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import uuid
from typing import Dict, List, Optional
import re

class PaymentDataProcessor:
    def __init__(self, file_path: Optional[str] = None):
        self.file_path = file_path
        self.df = None
        self.processed_data = None
    
    def load_and_parse_csv(self, csv_content: Optional[str] = None):
        try:
            if csv_content:
                lines = csv_content.strip().split('\n')
            elif self.file_path:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
            else:
                raise ValueError("Необходимо указать либо файл, либо содержимое CSV")
            
            transactions = []
            for line_num, line in enumerate(lines, 1):
                if not line.strip() or line.startswith('#'):
                    continue
                    
                parts = line.strip().split(',')
                if len(parts) >= 8:
                    try:
                        def parse_amount(amount_str: str):
                            if not amount_str:
                                return 0.0
                            clean_str = re.sub(r'[^0-9.]', '', amount_str)
                            return float(clean_str) if clean_str else 0.0
                        
                        transaction = {
                            'type': parts[0].strip(),
                            'amount': parse_amount(parts[1]),
                            'name_origin': parts[2].strip(),
                            'old_balance_origin': parse_amount(parts[3]),
                            'new_balance_origin': parse_amount(parts[4]),
                            'name_dest': parts[5].strip(),
                            'old_balance_dest': parse_amount(parts[6]),
                            'new_balance_dest': parse_amount(parts[7]),
                            'is_fraud': int(parts[8]) if len(parts) > 8 and parts[8].strip() else 0
                        }
                        transactions.append(transaction)
                    except (ValueError, IndexError):
                        continue
            
            if transactions:
                self.df = pd.DataFrame(transactions)
                print(f"Загружено {len(self.df)} транзакций")
            return self.df
            
        except Exception as e:
            print(f"Ошибка загрузки CSV: {e}")
            return None
    
    def convert_to_graph_data(self, sample_size: Optional[int] = None):
        if self.df is None or self.df.empty:
            print("Данные не загружены")
            return None
        
        df_sample = self.df
        if sample_size and sample_size < len(self.df):
            df_sample = self.df.sample(min(sample_size, len(self.df)))
        
        def determine_node_type(name: str):
            if not isinstance(name, str):
                return 'unknown'
            
            name_str = str(name).upper()
            if name_str.startswith('C'):
                return 'company' if random.random() > 0.5 else 'individual'
            elif name_str.startswith('M'):
                return 'individual'
            elif name_str.startswith('G'):
                return 'bank'
            else:
                return random.choice(['individual', 'company', 'bank'])
        
        nodes = {}
        all_names = set(df_sample['name_origin'].dropna().tolist() + 
                       df_sample['name_dest'].dropna().tolist())
        
        for name in all_names:
            if pd.isna(name):
                continue
                
            node_type = determine_node_type(name)
            
            origin_transactions = df_sample[df_sample['name_origin'] == name]
            dest_transactions = df_sample[df_sample['name_dest'] == name]
            
            total_out = origin_transactions['amount'].sum() if not origin_transactions.empty else 0
            total_in = dest_transactions['amount'].sum() if not dest_transactions.empty else 0
            
            risk_factors = []
            if len(origin_transactions) > 5:
                risk_factors.append(0.2)
            if total_out > 100000:
                risk_factors.append(0.3)
            if 'is_fraud' in df_sample.columns and (name in df_sample[df_sample['is_fraud'] == 1]['name_origin'].values):
                risk_factors.append(0.5)
            
            risk_score = min(sum(risk_factors) + random.uniform(0, 0.2), 1.0)
            balance = max(total_in - total_out, 1000) if total_in > total_out else max(1000, total_in)
            
            nodes[name] = {
                'id': str(name),
                'type': node_type,
                'risk_score': float(risk_score),
                'balance': float(balance),
                'transaction_count': len(origin_transactions) + len(dest_transactions),
                'country': random.choice(['US', 'UK', 'DE', 'CH', 'CY', 'RU']),
                'is_suspicious': risk_score > 0.7
            }
        
        edges = []
        start_date = datetime(2024, 1, 1)
        
        for idx, row in df_sample.iterrows():
            if pd.isna(row['name_origin']) or pd.isna(row['name_dest']):
                continue
            
            sender_data = nodes.get(str(row['name_origin']), {})
            receiver_data = nodes.get(str(row['name_dest']), {})
            
            sender_risk = sender_data.get('risk_score', 0.3)
            receiver_risk = receiver_data.get('risk_score', 0.3)
            
            base_risk = (sender_risk + receiver_risk) / 2
            amount_risk = min(float(row['amount']) / 50000, 0.4) if 'amount' in row else 0.1
            
            transaction_type = str(row.get('type', 'TRANSFER')).upper()
            type_risk = 0
            if transaction_type == 'CASH_OUT':
                type_risk = 0.3
            elif transaction_type == 'TRANSFER':
                type_risk = 0.1
            elif transaction_type == 'DEBT':
                type_risk = 0.2
            
            total_risk = min(base_risk + amount_risk + type_risk + random.uniform(-0.05, 0.05), 1.0)
            
            days_offset = random.randint(0, 90)
            hours_offset = random.randint(0, 23)
            timestamp = start_date + timedelta(days=days_offset, hours=hours_offset)
            
            is_fraud = bool('is_fraud' in row and row['is_fraud'] == 1)
            
            edge_data = {
                'id': f"tx_{idx}_{uuid.uuid4().hex[:8]}",
                'source': str(row['name_origin']),
                'target': str(row['name_dest']),
                'amount': float(row['amount']) if 'amount' in row else 0.0,
                'timestamp': timestamp.isoformat(),
                'type': transaction_type,
                'risk_score': float(total_risk),
                'is_flagged': total_risk > 0.7 or is_fraud,
                'is_fraud': is_fraud
            }
            
            edges.append(edge_data)
        
        self.processed_data = {
            'nodes': list(nodes.values()),
            'edges': edges,
            'metadata': {
                'source': 'real_csv_data',
                'total_nodes': len(nodes),
                'total_edges': len(edges),
                'processed_at': datetime.now().isoformat()
            }
        }
        
        print(f"Создан граф: {len(nodes)} узлов, {len(edges)} связей")
        return self.processed_data