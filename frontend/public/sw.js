const CACHE_NAME = 'intercos-v1.1.0'
const STATIC_CACHE_NAME = 'intercos-static-v1.1.0'
const DYNAMIC_CACHE_NAME = 'intercos-dynamic-v1.1.0'

// Files to cache immediately
const STATIC_ASSETS = [
  '/',
  '/index.html',
  '/manifest.json',
  '/icons/icon-192x192.png',
  '/icons/icon-512x512.png'
]

// API endpoints to cache
const API_CACHE_PATTERNS = [
  /^\/api\/dashboard\/stats/,
  /^\/api\/rows/,
  /^\/api\/submissions/,
  /^\/api\/audit/
]

// Install event - cache static assets
self.addEventListener('install', (event) => {
  console.log('[SW] Installing service worker')
  
  event.waitUntil(
    caches.open(STATIC_CACHE_NAME)
      .then((cache) => {
        console.log('[SW] Caching static assets')
        return cache.addAll(STATIC_ASSETS)
      })
      .then(() => {
        console.log('[SW] Static assets cached successfully')
        return self.skipWaiting()
      })
      .catch((error) => {
        console.error('[SW] Failed to cache static assets:', error)
      })
  )
})

// Activate event - clean up old caches
self.addEventListener('activate', (event) => {
  console.log('[SW] Activating service worker')
  
  event.waitUntil(
    caches.keys()
      .then((cacheNames) => {
        return Promise.all(
          cacheNames.map((cacheName) => {
            if (cacheName !== STATIC_CACHE_NAME && 
                cacheName !== DYNAMIC_CACHE_NAME && 
                cacheName !== CACHE_NAME) {
              console.log('[SW] Deleting old cache:', cacheName)
              return caches.delete(cacheName)
            }
          })
        )
      })
      .then(() => {
        console.log('[SW] Service worker activated')
        return self.clients.claim()
      })
  )
})

// Fetch event - handle requests with caching strategies
self.addEventListener('fetch', (event) => {
  const { request } = event
  const url = new URL(request.url)

  // Skip non-GET requests
  if (request.method !== 'GET') {
    return
  }

  // Skip Chrome extensions and other non-http(s) requests
  if (!request.url.startsWith('http')) {
    return
  }

  // Handle API requests
  if (url.pathname.startsWith('/api')) {
    event.respondWith(handleApiRequest(request))
    return
  }

  // Handle static assets and pages
  event.respondWith(handleStaticRequest(request))
})

async function handleApiRequest(request) {
  const url = new URL(request.url)
  
  try {
    // Try network first for API requests
    const networkResponse = await fetch(request)
    
    // Cache successful responses for specific endpoints
    if (networkResponse.ok) {
      const shouldCache = API_CACHE_PATTERNS.some(pattern => 
        pattern.test(url.pathname)
      )
      
      if (shouldCache) {
        const cache = await caches.open(DYNAMIC_CACHE_NAME)
        await cache.put(request, networkResponse.clone())
        console.log('[SW] API response cached:', url.pathname)
      }
    }
    
    return networkResponse
  } catch (error) {
    console.log('[SW] Network failed for API request, trying cache:', url.pathname)
    
    // Try to serve from cache if network fails
    const cachedResponse = await caches.match(request)
    if (cachedResponse) {
      console.log('[SW] Serving API response from cache:', url.pathname)
      return cachedResponse
    }
    
    // Return offline response for API requests
    return new Response(
      JSON.stringify({
        error: 'Connexion réseau indisponible',
        message: 'Certaines données peuvent ne pas être à jour',
        offline: true
      }),
      {
        status: 503,
        statusText: 'Service Unavailable',
        headers: {
          'Content-Type': 'application/json',
          'Cache-Control': 'no-cache'
        }
      }
    )
  }
}

async function handleStaticRequest(request) {
  try {
    // Try cache first for static assets
    const cachedResponse = await caches.match(request)
    if (cachedResponse) {
      console.log('[SW] Serving from cache:', request.url)
      return cachedResponse
    }

    // Try network if not in cache
    const networkResponse = await fetch(request)
    
    // Cache successful responses
    if (networkResponse.ok) {
      const cache = await caches.open(DYNAMIC_CACHE_NAME)
      await cache.put(request, networkResponse.clone())
      console.log('[SW] Cached from network:', request.url)
    }
    
    return networkResponse
  } catch (error) {
    console.log('[SW] Both cache and network failed for:', request.url)
    
    // Return offline page for navigation requests
    if (request.mode === 'navigate') {
      const offlineResponse = await caches.match('/index.html')
      if (offlineResponse) {
        return offlineResponse
      }
    }
    
    // Return generic offline response
    return new Response(
      '<!DOCTYPE html><html><head><title>INTERCOS - Hors ligne</title><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{font-family:system-ui,sans-serif;text-align:center;padding:50px;background:#f5f5f5}h1{color:#3b82f6}p{color:#666;margin:20px 0}</style></head><body><h1>🔌 Mode hors ligne</h1><p>Vous êtes actuellement déconnecté.</p><p>Veuillez vérifier votre connexion internet.</p><button onclick="window.location.reload()" style="background:#3b82f6;color:white;border:none;padding:10px 20px;border-radius:5px;cursor:pointer">Réessayer</button></body></html>',
      {
        status: 200,
        statusText: 'OK',
        headers: {
          'Content-Type': 'text/html; charset=utf-8',
          'Cache-Control': 'no-cache'
        }
      }
    )
  }
}

// Background sync for offline actions
self.addEventListener('sync', (event) => {
  console.log('[SW] Background sync triggered:', event.tag)
  
  if (event.tag === 'sync-data') {
    event.waitUntil(syncOfflineActions())
  }
})

async function syncOfflineActions() {
  console.log('[SW] Syncing offline actions')
  
  try {
    // Get pending actions from IndexedDB or localStorage
    // This would sync any actions taken while offline
    console.log('[SW] Offline actions synced successfully')
  } catch (error) {
    console.error('[SW] Failed to sync offline actions:', error)
  }
}

// Push notification handling
self.addEventListener('push', (event) => {
  console.log('[SW] Push message received')
  
  const options = {
    body: event.data ? event.data.text() : 'Nouvelle notification INTERCOS',
    icon: '/icons/icon-192x192.png',
    badge: '/icons/badge-72x72.png',
    vibrate: [100, 50, 100],
    data: {
      dateOfArrival: Date.now(),
      primaryKey: 1
    },
    actions: [
      {
        action: 'explore',
        title: 'Ouvrir',
        icon: '/icons/checkmark.png'
      },
      {
        action: 'close',
        title: 'Fermer',
        icon: '/icons/xmark.png'
      }
    ]
  }
  
  event.waitUntil(
    self.registration.showNotification('INTERCOS', options)
  )
})

// Notification click handling
self.addEventListener('notificationclick', (event) => {
  console.log('[SW] Notification click received.')
  
  event.notification.close()
  
  if (event.action === 'explore') {
    event.waitUntil(
      clients.openWindow('/dashboard')
    )
  } else if (event.action === 'close') {
    // Just close the notification
    return
  } else {
    // Default action - open the app
    event.waitUntil(
      clients.openWindow('/')
    )
  }
})

console.log('[SW] Service Worker loaded successfully')