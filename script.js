// Конфигурация
const API_BASE_URL = 'http://localhost:8000';
let graphData = null;
let selectedNode = null;
let svg = null;
let simulation = null;
let nodeScale = 8;
let linkOpacity = 0.6;

// Инициализация
window.addEventListener('DOMContentLoaded', () => {
    checkApiConnection();
    loadGraphData();
    
    setInterval(updateAnalytics, 10000);
});

// Проверка API
async function checkApiConnection() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        if (response.ok) {
            document.getElementById('apiStatus').textContent = 'online';
            document.getElementById('apiStatus').className = 'text-success';
            showNotification('API подключен', 'success');
        }
    } catch (error) {
        document.getElementById('apiStatus').textContent = 'offline';
        document.getElementById('apiStatus').className = 'text-danger';
        showNotification('API недоступен', 'error');
    }
}

// Загрузка графа
async function loadGraphData() {
    try {
        showLoading(true);
        const response = await fetch(`${API_BASE_URL}/api/graph`);
        graphData = await response.json();
        visualizeGraph();
        updateAnalytics();
        loadRecentTransactions();
        showLoading(false);
        showNotification('Граф загружен', 'success');
    } catch (error) {
        console.error('Ошибка загрузки:', error);
        showLoading(false);
        showNotification('Ошибка загрузки графа', 'error');
    }
}

// Визуализация графа
function visualizeGraph() {
    const container = document.getElementById('graphVisualization');
    const existingSvg = container.querySelector('svg');
    if (existingSvg) {
        existingSvg.remove();
    }
    
    const width = container.clientWidth;
    const height = container.clientHeight;
    
    svg = d3.select('#graphVisualization')
        .append('svg')
        .attr('width', width)
        .attr('height', height);
    
    const zoom = d3.zoom()
        .scaleExtent([0.1, 4])
        .on('zoom', (event) => {
            g.attr('transform', event.transform);
        });
    
    svg.call(zoom);
    
    const g = svg.append('g');
    
    // Создаем узлы и связи
    const nodes = graphData.nodes.map(node => ({
        ...node,
        radius: nodeScale + (node.risk_score || 0) * 5,
        x: Math.random() * width,
        y: Math.random() * height
    }));
    
    const links = graphData.links.map(link => ({
        ...link,
        source: nodes.find(n => n.id === link.source),
        target: nodes.find(n => n.id === link.target)
    }));
    
    // Обновляем счетчики
    updateCounters(nodes.length, links.length);
    
    // Рисуем связи
    const link = g.append('g')
        .selectAll('line')
        .data(links)
        .enter()
        .append('line')
        .attr('class', d => d.risk_score > 0.7 ? 'graph-edge-high-risk' : 'graph-edge-normal')
        .attr('stroke-width', 1)
        .attr('stroke-opacity', linkOpacity)
        .on('click', function(event, d) {
            showTransactionDetails(d);
            event.stopPropagation();
        });
    
    // Рисуем узлы
    const node = g.append('g')
        .selectAll('circle')
        .data(nodes)
        .enter()
        .append('circle')
        .attr('r', d => d.radius)
        .attr('fill', d => {
            const colors = {
                'individual': '#60a5fa',
                'bank': '#4f46e5',
                'company': '#7c3aed',
                'crypto_wallet': '#ec4899',
                'offshore': '#f59e0b',
                'unknown': '#6b7280'
            };
            return colors[d.type] || colors.unknown;
        })
        .attr('stroke', d => d.risk_score > 0.7 ? '#ef4444' : '#ffffff')
        .attr('stroke-width', d => d.risk_score > 0.7 ? 2 : 1)
        .call(d3.drag()
            .on('start', dragstarted)
            .on('drag', dragged)
            .on('end', dragended))
        .on('click', function(event, d) {
            selectNode(d);
            event.stopPropagation();
        });
    
    // Симуляция физики
    simulation = d3.forceSimulation(nodes)
        .force('link', d3.forceLink(links).id(d => d.id).distance(100))
        .force('charge', d3.forceManyBody().strength(-150))
        .force('center', d3.forceCenter(width / 2, height / 2))
        .on('tick', ticked);
    
    function ticked() {
        link
            .attr('x1', d => d.source.x)
            .attr('y1', d => d.source.y)
            .attr('x2', d => d.target.x)
            .attr('y2', d => d.target.y);
        
        node
            .attr('cx', d => d.x)
            .attr('cy', d => d.y);
    }
    
    function dragstarted(event) {
        if (!event.active) simulation.alphaTarget(0.3).restart();
        event.subject.fx = event.subject.x;
        event.subject.fy = event.subject.y;
    }
    
    function dragged(event) {
        event.subject.fx = event.x;
        event.subject.fy = event.y;
    }
    
    function dragended(event) {
        if (!event.active) simulation.alphaTarget(0);
        event.subject.fx = null;
        event.subject.fy = null;
    }
}

// Выбор узла
async function selectNode(node) {
    selectedNode = node;
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/graph/node/${node.id}`);
        const data = await response.json();
        
        const detailsDiv = document.getElementById('nodeDetails');
        detailsDiv.innerHTML = `
            <div class="space-y-4">
                <div class="flex items-center justify-between">
                    <div class="flex items-center space-x-3">
                        <div class="w-12 h-12 rounded-full bg-blue-500/20 flex items-center justify-center">
                            <i class="fas fa-user text-xl text-blue-400"></i>
                        </div>
                        <div>
                            <h4 class="font-bold text-lg">${node.id}</h4>
                            <div class="flex items-center space-x-2">
                                <span class="px-2 py-1 bg-gray-800 rounded text-xs">${node.type}</span>
                                <span class="px-2 py-1 bg-blue-900/50 rounded text-xs">${node.country || 'N/A'}</span>
                            </div>
                        </div>
                    </div>
                    
                    <div class="text-right">
                        <div class="text-2xl font-bold ${node.risk_score > 0.7 ? 'text-danger' : 'text-accent'}">
                            ${(node.risk_score * 100).toFixed(1)}%
                        </div>
                        <div class="text-xs text-gray-400">уровень риска</div>
                    </div>
                </div>
                
                <div class="grid grid-cols-2 gap-3">
                    <div class="bg-gray-800/50 p-3 rounded-lg">
                        <div class="text-xs text-gray-400 mb-1">Баланс</div>
                        <div class="text-lg font-bold">$${node.balance?.toLocaleString() || '0'}</div>
                    </div>
                    <div class="bg-gray-800/50 p-3 rounded-lg">
                        <div class="text-xs text-gray-400 mb-1">Тип</div>
                        <div class="text-lg font-bold capitalize">${node.type}</div>
                    </div>
                </div>
            </div>
        `;
        
    } catch (error) {
        console.error('Ошибка загрузки деталей узла:', error);
    }
}

// Поиск узла
async function searchNode() {
    const nodeId = document.getElementById('nodeSearch').value.trim();
    if (!nodeId) {
        showNotification('Введите ID узла', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/graph/node/${nodeId}`);
        if (!response.ok) {
            throw new Error('Узел не найден');
        }
        
        const data = await response.json();
        selectNode(data.node);
        showNotification(`Найден узел: ${nodeId}`, 'success');
        
    } catch (error) {
        showNotification('Узел не найден', 'error');
    }
}

// Добавление транзакции
async function addTransaction() {
    const source = document.getElementById('sourceNode').value.trim();
    const target = document.getElementById('targetNode').value.trim();
    const amount = parseFloat(document.getElementById('amount').value);
    
    if (!source || !target || !amount || amount <= 0) {
        showNotification('Заполните все поля', 'error');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/transaction`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                source: source,
                target: target,
                amount: amount,
                category: 'transfer',
                currency: 'USD'
            })
        });
        
        const result = await response.json();
        
        showNotification(
            `Транзакция добавлена! Риск: ${(result.risk_assessment.score * 100).toFixed(1)}%`,
            result.risk_assessment.score > 0.7 ? 'warning' : 'success'
        );
        
        // Очищаем поля
        document.getElementById('sourceNode').value = '';
        document.getElementById('targetNode').value = '';
        document.getElementById('amount').value = '';
        
        // Обновляем граф
        loadGraphData();
        
    } catch (error) {
        console.error('Ошибка добавления транзакции:', error);
        showNotification('Ошибка добавления транзакции', 'error');
    }
}

// Обновление аналитики
async function updateAnalytics() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/analytics`);
        const analytics = await response.json();
        
        document.getElementById('totalVolume').textContent = 
            `$${analytics.basic_stats.total_volume.toLocaleString()}`;
            
    } catch (error) {
        console.error('Ошибка обновления аналитики:', error);
    }
}

// Поиск аномалий
async function runAnomalyDetection() {
    try {
        showLoading(true);
        const response = await fetch(`${API_BASE_URL}/api/anomalies`);
        const anomalies = await response.json();
        
        const modal = document.getElementById('anomalyModal');
        const anomalyList = document.getElementById('anomalyList');
        
        anomalyList.innerHTML = '';
        
        if (anomalies.anomalies && anomalies.anomalies.length > 0) {
            anomalies.anomalies.forEach((anomaly, index) => {
                anomalyList.innerHTML += `
                    <div class="p-4 bg-gray-800/50 rounded-xl border border-gray-700">
                        <div class="flex items-start justify-between mb-3">
                            <div>
                                <div class="flex items-center space-x-2 mb-2">
                                    <span class="px-3 py-1 ${anomaly.severity === 'КРИТИЧЕСКИЙ' ? 'bg-red-500' : 'bg-orange-500'} rounded-full text-xs font-bold">
                                        ${anomaly.severity}
                                    </span>
                                    <span class="text-sm text-gray-400">#${index + 1}</span>
                                </div>
                                <h4 class="font-bold text-lg">
                                    ${anomaly.source} → ${anomaly.target}
                                </h4>
                            </div>
                            <div class="text-right">
                                <div class="text-2xl font-bold text-danger">${(anomaly.risk_score * 100).toFixed(1)}%</div>
                                <div class="text-xs text-gray-400">риск</div>
                            </div>
                        </div>
                        
                        <div class="grid grid-cols-2 gap-3 mb-3">
                            <div class="bg-gray-900/50 p-3 rounded-lg">
                                <div class="text-xs text-gray-400 mb-1">Сумма</div>
                                <div class="text-lg font-bold">$${anomaly.amount?.toLocaleString() || '0'}</div>
                            </div>
                            <div class="bg-gray-900/50 p-3 rounded-lg">
                                <div class="text-xs text-gray-400 mb-1">Причина</div>
                                <div class="text-lg font-bold">${anomaly.reason || 'High risk'}</div>
                            </div>
                        </div>
                    </div>
                `;
            });
        } else {
            anomalyList.innerHTML = `
                <div class="text-center py-12">
                    <i class="fas fa-check-circle text-6xl text-success mb-4"></i>
                    <h4 class="text-xl font-bold mb-2">Аномалий не обнаружено!</h4>
                </div>
            `;
        }
        
        modal.classList.remove('hidden');
        showLoading(false);
        
    } catch (error) {
        console.error('Ошибка поиска аномалий:', error);
        showNotification('Ошибка при поиске аномалий', 'error');
        showLoading(false);
    }
}

// Загрузка последних транзакций
async function loadRecentTransactions() {
    if (!graphData || !graphData.links) return;
    
    const recentTransactions = graphData.links
        .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
        .slice(0, 5);
    
    const transactionsDiv = document.getElementById('recentTransactions');
    transactionsDiv.innerHTML = '<h5 class="font-semibold mb-3 text-gray-300">Последние транзакции</h5>';
    
    recentTransactions.forEach(transaction => {
        const riskClass = transaction.risk_score > 0.7 ? 'border-l-red-500' :
                        transaction.risk_score > 0.4 ? 'border-l-yellow-500' : 'border-l-green-500';
        
        transactionsDiv.innerHTML += `
            <div class="p-3 bg-gray-800/30 rounded-lg border-l-4 ${riskClass}">
                <div class="flex justify-between items-center mb-2">
                    <div class="font-medium">${transaction.source} → ${transaction.target}</div>
                    <span class="text-xs text-gray-400">${new Date(transaction.timestamp).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}</span>
                </div>
                <div class="flex justify-between items-center">
                    <div class="text-lg font-bold">$${transaction.amount?.toLocaleString()}</div>
                    <div class="text-sm ${transaction.risk_score > 0.7 ? 'text-danger' : 'text-gray-400'}">
                        ${(transaction.risk_score * 100).toFixed(0)}%
                    </div>
                </div>
            </div>
        `;
    });
}

// Вспомогательные функции
function showLoading(show) {
    const loadingDiv = document.getElementById('graphLoading');
    if (show) {
        loadingDiv.classList.remove('hidden');
    } else {
        loadingDiv.classList.add('hidden');
    }
}

function updateCounters(nodeCount, edgeCount) {
    document.getElementById('nodeCount').textContent = nodeCount;
    document.getElementById('edgeCount').textContent = edgeCount;
}

function showTransactionDetails(transaction) {
    const detailsDiv = document.getElementById('nodeDetails');
    const riskClass = transaction.risk_score > 0.7 ? 'text-danger' : 
                     transaction.amount > 10000 ? 'text-accent' : 'text-primary';
    
    detailsDiv.innerHTML = `
        <div class="space-y-4">
            <div class="flex items-center justify-between">
                <h4 class="font-bold text-lg flex items-center">
                    <i class="fas fa-exchange-alt mr-2 ${riskClass}"></i>
                    Детали транзакции
                </h4>
                <span class="px-3 py-1 ${riskClass} bg-opacity-20 rounded-full text-sm">
                    ${transaction.risk_score > 0.7 ? 'Высокий риск' : 'Стандартная'}
                </span>
            </div>
            
            <div class="p-4 bg-gray-800/30 rounded-xl">
                <div class="flex items-center justify-between mb-4">
                    <div class="text-center">
                        <div class="text-sm text-gray-400 mb-1">Отправитель</div>
                        <div class="font-bold text-lg">${transaction.source || 'Неизвестно'}</div>
                    </div>
                    <div class="text-primary">
                        <i class="fas fa-arrow-right text-2xl"></i>
                    </div>
                    <div class="text-center">
                        <div class="text-sm text-gray-400 mb-1">Получатель</div>
                        <div class="font-bold text-lg">${transaction.target || 'Неизвестно'}</div>
                    </div>
                </div>
                
                <div class="space-y-3">
                    <div class="flex justify-between items-center p-3 bg-gray-900/50 rounded-lg">
                        <span class="text-gray-400">Сумма:</span>
                        <span class="text-xl font-bold">$${transaction.amount?.toLocaleString() || '0'}</span>
                    </div>
                    
                    <div class="grid grid-cols-2 gap-3">
                        <div class="p-3 bg-gray-900/50 rounded-lg">
                            <div class="text-xs text-gray-400 mb-1">Риск</div>
                            <div class="text-lg font-bold ${transaction.risk_score > 0.7 ? 'text-danger' : 'text-accent'}">
                                ${(transaction.risk_score * 100).toFixed(1)}%
                            </div>
                        </div>
                        <div class="p-3 bg-gray-900/50 rounded-lg">
                            <div class="text-xs text-gray-400 mb-1">Тип</div>
                            <div class="text-lg font-bold">${transaction.type || 'transfer'}</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function closeModal() {
    document.getElementById('anomalyModal').classList.add('hidden');
}

function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `fixed top-4 right-4 p-4 rounded-lg shadow-xl z-50 transform transition-all duration-300 ${
        type === 'success' ? 'bg-green-900/90 border border-green-700' :
        type === 'error' ? 'bg-red-900/90 border border-red-700' :
        'bg-blue-900/90 border border-blue-700'
    }`;
    notification.innerHTML = `
        <div class="flex items-center space-x-3">
            <i class="fas fa-${
                type === 'success' ? 'check-circle' :
                type === 'error' ? 'exclamation-circle' : 'info-circle'
            }"></i>
            <span>${message}</span>
        </div>
    `;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.transform = 'translateX(100%)';
        setTimeout(() => notification.remove(), 300);
    }, 3000);
}

// Экспорт функций
window.loadGraphData = loadGraphData;
window.runAnomalyDetection = runAnomalyDetection;
window.searchNode = searchNode;
window.addTransaction = addTransaction;
window.closeModal = closeModal;
window.showNotification = showNotification;