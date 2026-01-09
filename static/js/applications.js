// Get selected application IDs
function getSelectedApplicationIds() {
    const checkboxes = document.querySelectorAll('.application-checkbox:checked');
    return Array.from(checkboxes).map(cb => cb.value);
}

// Show toast notification
function showToast(message, type = 'info') {
    const toast = document.createElement('div');
    toast.className = `fixed bottom-4 right-4 px-6 py-3 rounded-lg text-white ${
        type === 'success' ? 'bg-green-600' :
        type === 'error' ? 'bg-red-600' :
        'bg-blue-600'
    }`;
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
}

// Refresh applications table
function refreshApplicationsTable() {
    window.location.reload();
}

// Get CSRF token from cookies
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Handle AI Call button click
function handleAICall(applicationId = null) {
    const selectedIds = applicationId ? [applicationId] : getSelectedApplicationIds();
    
    if (selectedIds.length === 0) {
        showToast('Please select at least one application', 'error');
        return;
    }

    // Show confirmation modal
    const modal = document.getElementById('aiCallModal');
    const confirmButton = document.getElementById('confirmAICall');
    const cancelButton = document.getElementById('cancelAICall');
    const modalTitle = document.getElementById('aiCallModalTitle');
    const modalBody = document.getElementById('aiCallModalBody');

    // Update modal content based on selection count
    if (selectedIds.length === 1) {
        modalTitle.textContent = 'Process Application with AI';
        modalBody.textContent = 'Are you sure you want to process this application with AI? This will analyze the CV and cover letter.';
    } else {
        modalTitle.textContent = 'Process Multiple Applications with AI';
        modalBody.textContent = `Are you sure you want to process ${selectedIds.length} applications with AI? This will analyze the CVs and cover letters for all selected applications.`;
    }

    // Show the modal
    modal.style.display = 'block';

    // Handle confirmation
    confirmButton.onclick = async () => {
        try {
            // Show loading state
            confirmButton.disabled = true;
            confirmButton.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Processing...';
            
            // Process each selected application
            for (const id of selectedIds) {
                const response = await fetch(`/api/applications/${id}/process/`, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': getCookie('csrftoken'),
                        'Content-Type': 'application/json'
                    }
                });

                if (!response.ok) {
                    const error = await response.json();
                    throw new Error(error.error || 'Failed to process application');
                }
            }

            // Show success message
            showToast(`Successfully processed ${selectedIds.length} application(s)`, 'success');
            
            // Refresh the table
            refreshApplicationsTable();
            
            // Close the modal
            modal.style.display = 'none';
            
        } catch (error) {
            console.error('Error:', error);
            showToast(error.message || 'Failed to process applications', 'error');
        } finally {
            // Reset button state
            confirmButton.disabled = false;
            confirmButton.innerHTML = 'Confirm';
        }
    };

    // Handle cancellation
    cancelButton.onclick = () => {
        modal.style.display = 'none';
    };

    // Close modal when clicking outside
    window.onclick = (event) => {
        if (event.target === modal) {
            modal.style.display = 'none';
        }
    };
} 