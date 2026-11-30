// Initialize Vercel Web Analytics
// This script loads the Vercel analytics tracking script dynamically
(() => {
  // Check if we're in a browser environment
  if (typeof window === 'undefined') return;
  
  // Initialize the analytics queue
  if (!window.va) {
    window.va = function va(...params) {
      if (!window.vaq) window.vaq = [];
      window.vaq.push(params);
    };
  }
  
  // Check if script is already loaded
  const scriptSrc = '/_vercel/insights/script.js';
  if (document.head.querySelector(`script[src*="${scriptSrc}"]`)) return;
  
  // Create and inject the analytics script
  const script = document.createElement('script');
  script.src = scriptSrc;
  script.defer = true;
  script.dataset.sdkn = '@vercel/analytics';
  script.dataset.sdkv = '2.0.1';
  
  script.onerror = () => {
    console.log(
      '[Vercel Web Analytics] Analytics tracking is not available in this environment. ' +
      'Enable Web Analytics for your project in the Vercel Dashboard.'
    );
  };
  
  document.head.appendChild(script);
})();
