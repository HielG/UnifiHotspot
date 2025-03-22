/**
 * Admin JavaScript for WiFi Hotspot
 * Handles admin panel interactions
 */

document.addEventListener('DOMContentLoaded', function() {
  // Confirmation dialogs for dangerous actions
  const confirmForms = document.querySelectorAll('form[data-confirm]');
  
  if (confirmForms.length > 0) {
    confirmForms.forEach(form => {
      form.addEventListener('submit', function(event) {
        const confirmMessage = this.getAttribute('data-confirm');
        if (!confirm(confirmMessage)) {
          event.preventDefault();
          return false;
        }
      });
    });
  }
  
  // Date range picker for transaction filtering
  const dateRangePicker = document.getElementById('date-range-picker');
  if (dateRangePicker) {
    // Implementation would depend on the library you're using
    // This is a placeholder for where you'd initialize date picker
  }
  
  // Toggle active status for airtime options
  const activeToggles = document.querySelectorAll('.active-toggle');
  if (activeToggles.length > 0) {
    activeToggles.forEach(toggle => {
      toggle.addEventListener('change', function() {
        const form = this.closest('form');
        if (form) {
          form.submit();
        }
      });
    });
  }
  
  // Password strength meter
  const passwordInput = document.getElementById('new_password');
  const passwordStrength = document.getElementById('password-strength');
  
  if (passwordInput && passwordStrength) {
    passwordInput.addEventListener('input', function() {
      const value = this.value;
      let strength = 0;
      let feedback = '';
      
      // Length check
      if (value.length >= 8) {
        strength += 1;
      }
      
      // Contains number
      if (/\d/.test(value)) {
        strength += 1;
      }
      
      // Contains lowercase
      if (/[a-z]/.test(value)) {
        strength += 1;
      }
      
      // Contains uppercase
      if (/[A-Z]/.test(value)) {
        strength += 1;
      }
      
      // Contains special char
      if (/[^A-Za-z0-9]/.test(value)) {
        strength += 1;
      }
      
      // Set the strength indicator
      if (value.length === 0) {
        passwordStrength.style.width = '0%';
        passwordStrength.className = 'progress-bar';
        feedback = '';
      } else if (strength < 2) {
        passwordStrength.style.width = '20%';
        passwordStrength.className = 'progress-bar bg-danger';
        feedback = 'Very weak';
      } else if (strength < 3) {
        passwordStrength.style.width = '40%';
        passwordStrength.className = 'progress-bar bg-warning';
        feedback = 'Weak';
      } else if (strength < 4) {
        passwordStrength.style.width = '60%';
        passwordStrength.className = 'progress-bar bg-info';
        feedback = 'Medium';
      } else if (strength < 5) {
        passwordStrength.style.width = '80%';
        passwordStrength.className = 'progress-bar bg-primary';
        feedback = 'Strong';
      } else {
        passwordStrength.style.width = '100%';
        passwordStrength.className = 'progress-bar bg-success';
        feedback = 'Very strong';
      }
      
      // Update feedback text
      const feedbackElement = document.getElementById('password-feedback');
      if (feedbackElement) {
        feedbackElement.textContent = feedback;
      }
    });
  }
  
  // Password confirmation validation
  const confirmPasswordInput = document.getElementById('confirm_password');
  const passwordMismatch = document.getElementById('password-mismatch');
  
  if (confirmPasswordInput && passwordInput && passwordMismatch) {
    confirmPasswordInput.addEventListener('input', function() {
      if (this.value !== passwordInput.value) {
        passwordMismatch.style.display = 'block';
      } else {
        passwordMismatch.style.display = 'none';
      }
    });
  }
  
  // Handle expand/collapse sections in transaction details
  const expandButtons = document.querySelectorAll('.expand-btn');
  if (expandButtons.length > 0) {
    expandButtons.forEach(button => {
      button.addEventListener('click', function() {
        const targetId = this.getAttribute('data-target');
        const targetElement = document.getElementById(targetId);
        
        if (targetElement) {
          // Toggle the expanded state
          if (targetElement.classList.contains('show')) {
            targetElement.classList.remove('show');
            this.innerHTML = '<i class="bi bi-chevron-down"></i> Show More';
          } else {
            targetElement.classList.add('show');
            this.innerHTML = '<i class="bi bi-chevron-up"></i> Show Less';
          }
        }
      });
    });
  }
  
  // Format currency values
  const currencyElements = document.querySelectorAll('.currency-value');
  if (currencyElements.length > 0) {
    currencyElements.forEach(element => {
      const value = parseFloat(element.textContent);
      if (!isNaN(value)) {
        element.textContent = value.toFixed(2);
      }
    });
  }
});
