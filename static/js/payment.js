/**
 * Payment JavaScript for WiFi Hotspot
 * Handles payment processing and status checking
 */

document.addEventListener('DOMContentLoaded', function() {
  // Get transaction ID from data attribute
  const paymentContainer = document.getElementById('payment-container');
  
  if (!paymentContainer) return;
  
  const transactionId = paymentContainer.getAttribute('data-transaction-id');
  const paymentStatusElement = document.getElementById('payment-status');
  const paymentErrorElement = document.getElementById('payment-error');
  const checkoutFrame = document.getElementById('checkout-frame');
  let checkoutUrl = '';
  
  // Create the GCash payment
  function createPayment() {
    // Show loading state
    showLoadingState('Initializing payment...');
    
    // Send request to create payment
    fetch('/api/create-payment', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        transaction_id: transactionId
      })
    })
    .then(response => response.json())
    .then(data => {
      if (data.success) {
        // Store checkout URL
        checkoutUrl = data.checkout_url;
        
        // Update message and show checkout frame
        showLoadingState('Payment initialized. Please complete the payment...');
        
        // Check if iframe is preferred or redirect is needed
        if (checkoutFrame) {
          checkoutFrame.src = checkoutUrl;
          checkoutFrame.style.display = 'block';
        } else {
          // Open in new tab if iframe not available
          window.open(checkoutUrl, '_blank');
        }
        
        // Start checking payment status
        startPaymentCheck();
      } else {
        // Show error
        showErrorState(data.error || 'Failed to initialize payment');
      }
    })
    .catch(error => {
      console.error('Error creating payment:', error);
      showErrorState('Network error occurred. Please try again.');
    });
  }
  
  // Start checking payment status periodically
  function startPaymentCheck() {
    let checkCount = 0;
    const maxChecks = 60; // Stop checking after 5 minutes (5s * 60)
    
    const checkInterval = setInterval(() => {
      checkCount++;
      
      // Check payment status
      fetch(`/api/check-payment/${transactionId}`)
        .then(response => response.json())
        .then(data => {
          if (data.success) {
            if (data.status === 'completed') {
              // Payment completed successfully
              clearInterval(checkInterval);
              showSuccessState();
              
              // Redirect to success page
              setTimeout(() => {
                window.location.href = data.redirect_url;
              }, 2000);
            } else if (data.status === 'failed') {
              // Payment failed
              clearInterval(checkInterval);
              showErrorState('Payment failed: ' + (data.error || 'Unknown error'));
              
              // Redirect to failure page if URL provided
              if (data.redirect_url) {
                setTimeout(() => {
                  window.location.href = data.redirect_url;
                }, 2000);
              }
            }
            // Otherwise keep checking (status still pending)
          } else {
            if (checkCount >= maxChecks) {
              // Stop checking after max attempts
              clearInterval(checkInterval);
              showErrorState('Payment verification timed out. Please contact support.');
            }
          }
        })
        .catch(error => {
          console.error('Error checking payment:', error);
          
          // Don't stop the interval on network errors, just keep trying
          if (checkCount >= maxChecks) {
            clearInterval(checkInterval);
            showErrorState('Payment verification failed due to network issues. Please contact support.');
          }
        });
    }, 5000); // Check every 5 seconds
  }
  
  // Helper functions for UI state
  function showLoadingState(message) {
    if (paymentStatusElement) {
      paymentStatusElement.innerHTML = `
        <div class="spinner-border text-primary" role="status">
          <span class="visually-hidden">Loading...</span>
        </div>
        <p class="mt-3">${message}</p>
      `;
      paymentStatusElement.style.display = 'flex';
    }
    
    if (paymentErrorElement) {
      paymentErrorElement.style.display = 'none';
    }
  }
  
  function showErrorState(message) {
    if (paymentStatusElement) {
      paymentStatusElement.style.display = 'none';
    }
    
    if (paymentErrorElement) {
      paymentErrorElement.innerHTML = `
        <div class="alert alert-danger" role="alert">
          <i class="bi bi-exclamation-triangle-fill me-2"></i>
          ${message}
        </div>
        <button class="btn btn-outline-primary mt-3" onclick="window.location.reload()">
          Try Again
        </button>
      `;
      paymentErrorElement.style.display = 'block';
    }
    
    if (checkoutFrame) {
      checkoutFrame.style.display = 'none';
    }
  }
  
  function showSuccessState() {
    if (paymentStatusElement) {
      paymentStatusElement.innerHTML = `
        <div class="success-checkmark">
          <i class="bi bi-check-circle-fill"></i>
        </div>
        <p class="mt-3">Payment successful! Redirecting to confirmation page...</p>
      `;
      paymentStatusElement.style.display = 'flex';
    }
    
    if (paymentErrorElement) {
      paymentErrorElement.style.display = 'none';
    }
    
    if (checkoutFrame) {
      checkoutFrame.style.display = 'none';
    }
  }
  
  // Initialize the payment process when page loads
  if (transactionId) {
    createPayment();
  } else {
    showErrorState('Invalid transaction ID');
  }
  
  // Manual retry button
  const retryButton = document.getElementById('retry-payment');
  if (retryButton) {
    retryButton.addEventListener('click', function() {
      createPayment();
    });
  }
  
  // Open GCash app if on mobile
  const openGCashButton = document.getElementById('open-gcash-app');
  if (openGCashButton && checkoutUrl) {
    openGCashButton.addEventListener('click', function() {
      // Try to open GCash app with the URL
      window.location.href = checkoutUrl.replace('https://', 'gcash://');
      
      // Fallback to opening in new tab if app doesn't open
      setTimeout(() => {
        window.open(checkoutUrl, '_blank');
      }, 1000);
    });
  }
});
