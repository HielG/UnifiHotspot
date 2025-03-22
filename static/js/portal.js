/**
 * Portal JavaScript for WiFi Hotspot
 * Handles client-side interactions for the hotspot portal
 */

document.addEventListener('DOMContentLoaded', function() {
  // Handle airtime option selection
  const airtimeOptions = document.querySelectorAll('.airtime-option');
  
  if (airtimeOptions.length > 0) {
    airtimeOptions.forEach(option => {
      option.addEventListener('click', function() {
        // Remove selected class from all options
        airtimeOptions.forEach(opt => opt.classList.remove('selected'));
        
        // Add selected class to clicked option
        this.classList.add('selected');
        
        // Enable the continue button
        const continueBtn = document.getElementById('continue-btn');
        if (continueBtn) {
          continueBtn.disabled = false;
          
          // Update the button URL with the selected option ID
          const optionId = this.getAttribute('data-option-id');
          continueBtn.setAttribute('href', `/payment/${optionId}`);
        }
      });
    });
  }
  
  // Terms and conditions checkbox
  const termsCheckbox = document.getElementById('terms-checkbox');
  const continueBtn = document.getElementById('continue-btn');
  
  if (termsCheckbox && continueBtn) {
    termsCheckbox.addEventListener('change', function() {
      // Only enable the button if an option is selected and terms are checked
      const selectedOption = document.querySelector('.airtime-option.selected');
      continueBtn.disabled = !(this.checked && selectedOption);
    });
  }
  
  // Handle loading spinner
  const loadingSpinners = document.querySelectorAll('.loading-spinner');
  if (loadingSpinners.length > 0) {
    loadingSpinners.forEach(spinner => {
      spinner.style.display = 'none';
    });
  }
  
  // Function to show loading spinner
  window.showLoading = function() {
    const loadingSpinners = document.querySelectorAll('.loading-spinner');
    if (loadingSpinners.length > 0) {
      loadingSpinners.forEach(spinner => {
        spinner.style.display = 'inline-block';
      });
    }
    
    // Disable submit buttons
    const submitButtons = document.querySelectorAll('button[type="submit"]');
    if (submitButtons.length > 0) {
      submitButtons.forEach(button => {
        button.disabled = true;
      });
    }
  };
  
  // Add event listener to all forms to show loading spinner on submit
  const forms = document.querySelectorAll('form');
  if (forms.length > 0) {
    forms.forEach(form => {
      form.addEventListener('submit', function() {
        window.showLoading();
      });
    });
  }
  
  // Auto-copy voucher code when clicked
  const voucherCode = document.getElementById('voucher-code');
  if (voucherCode) {
    voucherCode.addEventListener('click', function() {
      const code = this.textContent;
      navigator.clipboard.writeText(code).then(() => {
        // Show feedback that it was copied
        const copyFeedback = document.getElementById('copy-feedback');
        if (copyFeedback) {
          copyFeedback.style.opacity = '1';
          setTimeout(() => {
            copyFeedback.style.opacity = '0';
          }, 2000);
        }
      });
    });
  }
});
