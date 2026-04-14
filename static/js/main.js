document.addEventListener('DOMContentLoaded', () => {

  window.showToast = function(message, type = 'info', icon = 'info-circle') {
      const container = document.getElementById('toast-container');
      if (!container) return;

      const toast = document.createElement('div');
      toast.className = `toast toast-${type}`;
      
      let iconHtml = `<i class="fas fa-${icon}"></i>`;
      toast.innerHTML = `${iconHtml} <span>${message}</span>`;
      
      container.appendChild(toast);
      
      // Trigger animation
      setTimeout(() => toast.classList.add('show'), 10);
      
      // Remove after 3 seconds
      setTimeout(() => {
          toast.classList.remove('show');
          setTimeout(() => toast.remove(), 400); // Wait for transition
      }, 3000);
  };

  // Mobile menu toggle
  const mobileToggle = document.querySelector('.mobile-toggle');
  const navLinks = document.querySelector('.nav-links');
  if (mobileToggle && navLinks) {
      mobileToggle.addEventListener('click', () => {
          navLinks.classList.toggle('active');
      });
  }

  // Parse existing django messages silently output to the DOM
  const hiddenMessages = document.querySelectorAll('.messages-hidden .django-msg');
  hiddenMessages.forEach(msg => {
      const text = msg.textContent.trim();
      const tag = msg.dataset.tag;
      let type = 'info';
      let icon = 'info-circle';
      if (tag === 'success') { type = 'success'; icon = 'check-circle'; }
      if (tag === 'error') { type = 'error'; icon = 'exclamation-triangle'; }
      if (tag === 'warning') { type = 'warning'; icon = 'exclamation-circle'; }
      showToast(text, type, icon);
  });

  // Intercept Add to Cart Forms
  const addToCartForms = document.querySelectorAll('.ajax-add-to-cart');
  addToCartForms.forEach(form => {
      form.addEventListener('submit', function(e) {
          e.preventDefault();
          const btn = form.querySelector('button[type="submit"]');
          if (btn) btn.classList.add('loading');

          const formData = new FormData(form);
          
          fetch(form.action, {
              method: 'POST',
              body: formData,
              headers: {
                  'X-Requested-With': 'XMLHttpRequest'
              }
          })
          .then(response => response.json())
          .then(data => {
              if (btn) btn.classList.remove('loading');
              
              if (data.status === 'success') {
                  showToast(data.message, 'success', 'check-circle');
                  // update cart badge
                  const badge = document.querySelector('.cart-badge');
                  if (badge) {
                      badge.textContent = data.cart_count;
                      badge.classList.add('pop');
                      setTimeout(() => badge.classList.remove('pop'), 300);
                  } else if (data.cart_count > 0) {
                      // Need to create badge icon
                      const cartLink = document.querySelector('.cart-link');
                      if (cartLink) {
                          const newBadge = document.createElement('span');
                          newBadge.className = 'cart-badge pop';
                          newBadge.textContent = data.cart_count;
                          cartLink.appendChild(newBadge);
                          setTimeout(() => newBadge.classList.remove('pop'), 300);
                      }
                  }
              } else if (data.status === 'error') {
                  showToast(data.message, 'error', 'times-circle');
              } else if (data.redirect) {
                  // If unauthenticated, it might return a redirect
                  window.location.href = data.redirect;
              }
          })
          .catch(err => {
              if (btn) btn.classList.remove('loading');
              showToast('An error occurred. Please try again.', 'error', 'exclamation-triangle');
              console.error('Add to Cart Error:', err);
          });
      });
  });

  // Intercept Update Cart Forms
  document.addEventListener('submit', function(e) {
      if (e.target.classList.contains('ajax-update-cart')) {
          e.preventDefault();
          const form = e.target;
          const btn = form.querySelector('button[type="submit"]');
          if (btn) btn.classList.add('loading');
          
          fetch(form.action, {
              method: 'POST',
              body: new FormData(form),
              headers: { 'X-Requested-With': 'XMLHttpRequest' }
          })
          .then(res => res.json())
          .then(data => {
              if (btn) btn.classList.remove('loading');
              
              if (data.status === 'success') {
                  // If item removed
                  if (data.item_removed) {
                      const itemRow = form.closest('.cart-item');
                      itemRow.classList.add('removing');
                      setTimeout(() => itemRow.remove(), 300);
                  } else {
                      // Update quantity and subtotal
                      const qtySpan = form.parentElement.querySelector('.qty-num');
                      if (qtySpan) qtySpan.textContent = data.item_quantity;
                      
                      const itemRow = form.closest('.cart-item');
                      const subtotalDiv = itemRow.querySelector('.ci-sub');
                      if (subtotalDiv) subtotalDiv.innerHTML = `&#8377;${data.item_subtotal.toFixed(2)}`;
                  }
                  
                  // Update summary and header
                  if (data.cart_count === 0) {
                      setTimeout(() => {
                          const wrapper = document.getElementById('cart-wrapper');
                          const template = document.getElementById('empty-cart-template');
                          if (wrapper && template) {
                              wrapper.innerHTML = template.innerHTML;
                          }
                      }, 300);
                  } else {
                      const hCount = document.getElementById('cart-header-count');
                      if (hCount) hCount.textContent = data.cart_count;
                      
                      const sItems = document.getElementById('summary-items');
                      if (sItems) sItems.textContent = data.cart_count;
                      
                      const sSubTotal = document.getElementById('summary-subtotal');
                      if (sSubTotal) sSubTotal.innerHTML = `&#8377;${data.cart_total.toFixed(2)}`;
                      
                      const deliveryElement = document.getElementById('summary-delivery');
                      const freeDeliveryMsg = document.getElementById('summary-free-delivery-msg');
                      const sTotal = document.getElementById('summary-total');
                      
                      let deliveryFee = 49;
                      if (data.cart_total >= 499) {
                          deliveryFee = 0;
                          if (deliveryElement) deliveryElement.textContent = 'FREE';
                          if (freeDeliveryMsg) freeDeliveryMsg.style.display = 'none';
                      } else {
                          if (deliveryElement) deliveryElement.innerHTML = '&#8377;49.00';
                          if (freeDeliveryMsg) {
                              freeDeliveryMsg.style.display = 'flex';
                              const shortage = document.getElementById('summary-shortage');
                              if (shortage) shortage.textContent = (499 - data.cart_total).toFixed(2);
                          }
                      }
                      
                      if (sTotal) sTotal.innerHTML = `&#8377;${(data.cart_total + deliveryFee).toFixed(2)}`;
                  }
                  
                  // Update header cart badge
                  const badge = document.querySelector('.cart-badge');
                  if (badge) {
                      badge.textContent = data.cart_count;
                      if (data.cart_count === 0) badge.remove();
                  }
              } else {
                  window.showToast(data.message || "Error updating cart", "error");
              }
          })
          .catch(err => {
              if (btn) btn.classList.remove('loading');
              console.error(err);
              window.showToast("Network error", "error");
          });
      }
  });

});
