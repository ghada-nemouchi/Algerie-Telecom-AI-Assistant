// Configuration
const API_BASE = '/api';
let chatHistory = [];

// DOM Elements
const chatMessages = document.getElementById('chatMessages');
const questionInput = document.getElementById('questionInput');
const askBtn = document.getElementById('askBtn');
const uploadForm = document.getElementById('uploadForm');

// Fonction pour ajouter un message au chat
function addMessage(content, isUser = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isUser ? 'user' : 'system'}`;
    
    const timestamp = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    messageDiv.innerHTML = `
        <div class="avatar">
            <i class="fas fa-${isUser ? 'user' : 'robot'}"></i>
        </div>
        <div class="message-content">
            <div class="message-header">
                <strong>${isUser ? 'Vous' : 'Assistant Commercial'}</strong>
                <span class="time">${timestamp}</span>
            </div>
            <p>${content}</p>
        </div>
    `;
    
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    // Sauvegarder dans l'historique
    chatHistory.push({
        role: isUser ? 'user' : 'assistant',
        content: content,
        timestamp: new Date().toISOString()
    });
}

// Fonction pour poser une question à l'API
async function askQuestion(question) {
    if (!question.trim()) return;
    
    // Afficher la question
    addMessage(question, true);
    
    // Effacer le champ
    questionInput.value = '';
    
    // Afficher chargement
    const loadingDiv = document.createElement('div');
    loadingDiv.className = 'message system';
    loadingDiv.innerHTML = `
        <div class="avatar">
            <i class="fas fa-robot"></i>
        </div>
        <div class="message-content">
            <div class="message-header">
                <strong>Assistant Commercial</strong>
                <span class="time">${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
            </div>
            <p><i class="fas fa-spinner fa-spin"></i> Recherche en cours dans nos documents...</p>
        </div>
    `;
    chatMessages.appendChild(loadingDiv);
    
    try {
        const response = await fetch(`${API_BASE}/ask`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ question: question })
        });
        
        chatMessages.removeChild(loadingDiv);
        
        if (!response.ok) throw new Error(`Erreur HTTP: ${response.status}`);
        
        const data = await response.json();
        
        if (data.status === 'success') {
            // Formater la réponse pour un meilleur affichage
            const formattedAnswer = formatAnswer(data.answer);
            addMessage(formattedAnswer);
            
            // Mettre à jour les offres recommandées dans la sidebar
            updateRecommendedOffers(question);
        } else {
            addMessage(`❌ **Erreur**\n\nDésolé, une erreur s'est produite: ${data.error}`);
        }
    } catch (error) {
        console.error('Erreur:', error);
        if (loadingDiv.parentNode === chatMessages) {
            chatMessages.removeChild(loadingDiv);
        }
        addMessage("❌ **Service temporairement indisponible**\n\nVeuillez réessayer dans quelques instants.");
    }
}

// Fonction pour formater la réponse avec du HTML
function formatAnswer(text) {
    // Convertir les sauts de ligne en <br>
    let formatted = text.replace(/\n\n/g, '</p><p>');
    formatted = formatted.replace(/\n/g, '<br>');
    
    // Mettre en forme les titres
    formatted = formatted.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    formatted = formatted.replace(/\*(.*?)\*/g, '<em>$1</em>');
    
    // Ajouter des icônes
    formatted = formatted.replace(/📖/g, '<i class="fas fa-file-alt"></i>');
    formatted = formatted.replace(/📊/g, '<i class="fas fa-chart-bar"></i>');
    formatted = formatted.replace(/📝/g, '<i class="fas fa-file-signature"></i>');
    formatted = formatted.replace(/💡/g, '<i class="fas fa-lightbulb"></i>');
    formatted = formatted.replace(/✅/g, '<i class="fas fa-check-circle"></i>');
    formatted = formatted.replace(/🔍/g, '<i class="fas fa-search"></i>');
    formatted = formatted.replace(/📋/g, '<i class="fas fa-clipboard-list"></i>');
    formatted = formatted.replace(/🤔/g, '<i class="fas fa-question-circle"></i>');
    
    // Créer des listes
    formatted = formatted.replace(/• (.*?)(?=<br>|$)/g, '<li>$1</li>');
    formatted = formatted.replace(/(<li>.*<\/li>)/g, '<ul>$1</ul>');
    
    return formatted;
}
// Fonction pour les questions rapides
function askQuickQuestion(question) {
    questionInput.value = question;
    askQuestion(question);
}

// Fonction pour mettre à jour les offres recommandées (simulée)
function updateRecommendedOffers(question) {
    // Dans une version réelle, cette fonction mettrait à jour le sidebar
    // avec les offres réelles retournées par l'API
    
    console.log('Mise à jour des offres pour:', question);
    
    // Simulation: changer la couleur des cartes existantes
    const offerCards = document.querySelectorAll('.offer-card');
    offerCards.forEach(card => {
        card.style.transform = 'scale(1.02)';
        card.style.boxShadow = '0 8px 16px rgba(0,0,0,0.15)';
        
        setTimeout(() => {
            card.style.transform = '';
            card.style.boxShadow = '';
        }, 1000);
    });
}

// Gestion de l'upload de PDF
if (uploadForm) {
    uploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const fileInput = document.getElementById('pdfFile');
        if (!fileInput.files[0]) {
            alert('Veuillez sélectionner un fichier PDF');
            return;
        }
        
        const formData = new FormData();
        formData.append('file', fileInput.files[0]);
        
        try {
            const response = await fetch(`${API_BASE}/index`, {
                method: 'POST',
                body: formData
            });
            
            const data = await response.json();
            
            if (data.status === 'success') {
                // Afficher un message de succès
                addMessage(`✅ Document "${data.file}" a été indexé avec succès!`);
                
                // Réinitialiser le formulaire
                uploadForm.reset();
                
                // Mettre à jour les statistiques
                updateDocumentCount();
            } else {
                alert(`Erreur: ${data.error}`);
            }
        } catch (error) {
            console.error('Erreur upload:', error);
            alert('Erreur lors de l\'upload du fichier');
        }
    });
}

// Mise à jour du compteur de documents (simulé)
function updateDocumentCount() {
    const statElement = document.querySelector('.stat span');
    if (statElement) {
        const currentCount = parseInt(statElement.textContent) || 42;
        statElement.textContent = `${currentCount + 1} documents indexés`;
    }
}

// Gestion de la touche Entrée pour envoyer
questionInput.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        askQuestion(questionInput.value);
    }
});

// Gestion du clic sur le bouton Envoyer
askBtn.addEventListener('click', () => {
    askQuestion(questionInput.value);
});

// Initialisation
document.addEventListener('DOMContentLoaded', () => {
    // Récupérer l'historique des conversations
    fetch(`${API_BASE}/chat/history`)
        .then(response => response.json())
        .then(data => {
            if (data.history) {
                chatHistory = data.history;
            }
        })
        .catch(error => console.error('Erreur chargement historique:', error));
    
    // Focus sur le champ de saisie
    questionInput.focus();
    
    // Ajouter un exemple de question si le chat est vide
    if (chatMessages.children.length <= 3) {
        setTimeout(() => {
            if (questionInput.value === '') {
                questionInput.placeholder = "Exemple: 'Quelles sont les conventions avec le secteur bancaire ?'";
            }
        }, 1000);
    }
});

// Fonction pour exporter l'historique
function exportChatHistory() {
    const historyText = chatHistory.map(msg => 
        `${msg.role === 'user' ? 'Vous' : 'Assistant'}: ${msg.content}\n`
    ).join('\n');
    
    const blob = new Blob([historyText], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    
    const a = document.createElement('a');
    a.href = url;
    a.download = `chat_history_${new Date().toISOString().split('T')[0]}.txt`;
    a.click();
    
    URL.revokeObjectURL(url);
}
// Fonction pour adapter la taille du textarea
function autoResizeTextarea() {
    const textarea = document.getElementById('questionInput');
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 120) + 'px';
}

// Fonction pour mettre le focus et maximiser l'expérience
function maximizeChatExperience() {
    // Mettre le focus sur l'input
    document.getElementById('questionInput').focus();
    
    // Masquer le footer sur le scroll
    let lastScrollTop = 0;
    const footer = document.querySelector('.main-footer');
    
    window.addEventListener('scroll', function() {
        let scrollTop = window.pageYOffset || document.documentElement.scrollTop;
        if (scrollTop > lastScrollTop) {
            // Scroll down
            footer.style.opacity = '0.7';
            footer.style.transform = 'translateY(10px)';
        } else {
            // Scroll up
            footer.style.opacity = '1';
            footer.style.transform = 'translateY(0)';
        }
        lastScrollTop = scrollTop;
    });
    
    // Auto-resize du textarea
    const textarea = document.getElementById('questionInput');
    textarea.addEventListener('input', autoResizeTextarea);
    
    // Effet de pulse sur le bouton envoyer
    const sendBtn = document.getElementById('askBtn');
    setInterval(() => {
        if (textarea.value.trim().length > 0 && !sendBtn.classList.contains('pulse')) {
            sendBtn.classList.add('pulse');
        } else if (textarea.value.trim().length === 0) {
            sendBtn.classList.remove('pulse');
        }
    }, 1000);
}

// Initialisation
document.addEventListener('DOMContentLoaded', function() {
    maximizeChatExperience();
    autoResizeTextarea();
    
    // Raccourci clavier Ctrl+Enter pour envoyer
    document.getElementById('questionInput').addEventListener('keydown', function(e) {
        if (e.ctrlKey && e.key === 'Enter') {
            e.preventDefault();
            askQuestion(this.value);
        }
    });
});