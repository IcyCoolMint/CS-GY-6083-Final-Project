// ==================== UTILITIES ====================

function showAlert(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.role = 'alert';
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            alertDiv.remove();
        }, 5000);
    }
}

// ==================== MESSAGE POSTING ====================

function postMessage(event) {
    event.preventDefault();
    
    const form = event.target;
    const body = form.querySelector('textarea[name="body"]').value;
    const workspaceId = form.dataset.workspaceId;
    const channelName = form.dataset.channelName;
    
    if (!body.trim()) {
        showAlert('Message cannot be empty', 'warning');
        return;
    }
    
    const formData = new FormData();
    formData.append('body', body);
    
    fetch(`/workspace/${workspaceId}/channel/${channelName}/message`, {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            form.reset();
            showAlert('Message posted!', 'success');
            // Reload messages after a short delay
            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            showAlert(data.message, 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showAlert('Error posting message', 'danger');
    });
}

// ==================== WORKSPACE INVITATION ====================

function sendWorkspaceInvitation(event) {
    event.preventDefault();
    
    const form = event.target;
    const email = form.querySelector('input[name="email"]').value;
    const workspaceId = form.dataset.workspaceId;
    
    if (!email.trim()) {
        showAlert('Email is required', 'warning');
        return;
    }
    
    const formData = new FormData();
    formData.append('email', email);
    
    fetch(`/workspace/${workspaceId}/invite`, {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            form.reset();
            showAlert(data.message, 'success');
            // Reload page to show new invitation
            setTimeout(() => {
                location.reload();
            }, 1000);
        } else {
            showAlert(data.message, 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showAlert('Error sending invitation', 'danger');
    });
}

// ==================== NICKNAME UPDATE ====================

function updateWorkspaceNickname(event) {
    event.preventDefault();
    
    const form = event.target;
    const nickname = form.querySelector('input[name="nickname"]').value;
    const workspaceId = form.dataset.workspaceId;
    
    const formData = new FormData();
    formData.append('nickname', nickname);
    
    fetch(`/workspace/${workspaceId}/nickname`, {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            showAlert(data.message, 'success');
            closeModal('nicknameModal');
            // Reload page to show updated nickname
            setTimeout(() => {
                location.reload();
            }, 500);
        } else {
            showAlert(data.message, 'danger');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showAlert('Error updating nickname', 'danger');
    });
}

// ==================== SEARCH ====================

function handleSearch(event) {
    event.preventDefault();
    const searchInput = document.querySelector('input[name="q"]');
    if (searchInput.value.trim()) {
        window.location.href = `/search?q=${encodeURIComponent(searchInput.value)}`;
    }
}

// ==================== MODAL HANDLING ====================

function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.style.display = 'flex';
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.style.display = 'none';
    }
}

// Close modal when clicking outside
window.addEventListener('click', function(event) {
    if (event.target.classList.contains('modal')) {
        event.target.style.display = 'none';
    }
});

// ==================== FORM VALIDATION ====================

function validateEmail(email) {
    const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return re.test(email);
}

function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;
    
    const inputs = form.querySelectorAll('input[required], textarea[required], select[required]');
    for (let input of inputs) {
        if (!input.value.trim()) {
            showAlert(`${input.placeholder || input.name} is required`, 'warning');
            return false;
        }
        
        if (input.type === 'email' && !validateEmail(input.value)) {
            showAlert('Invalid email address', 'warning');
            return false;
        }
    }
    
    return true;
}



// ==================== INITIALIZATION ====================

document.addEventListener('DOMContentLoaded', function() {
    // Setup click handlers for modals
    const closeButtons = document.querySelectorAll('.modal-close, .btn-close');
    closeButtons.forEach(btn => {
        btn.addEventListener('click', function(e) {
            const modal = this.closest('.modal');
            if (modal) {
                modal.style.display = 'none';
            }
        });
    });
    
    // Setup form handlers
    const messageForm = document.getElementById('messageForm');
    if (messageForm) {
        messageForm.addEventListener('submit', postMessage);
    }
    
    const invitationForm = document.getElementById('invitationForm');
    if (invitationForm) {
        invitationForm.addEventListener('submit', sendWorkspaceInvitation);
    }
    
    const nicknameForm = document.getElementById('nicknameForm');
    if (nicknameForm) {
        nicknameForm.addEventListener('submit', updateWorkspaceNickname);
    }
    
    const searchForm = document.querySelector('form[onsubmit*="handleSearch"]');
    if (searchForm) {
        searchForm.addEventListener('submit', handleSearch);
    }
});