import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import AdminLayout from '@/core/layouts/AdminLayout.vue'
import SellerDashboardLayout from '@/core/layouts/SellerDashboardLayout.vue'
import StorefrontLayout from '@/core/layouts/StorefrontLayout.vue'
import { registerAuthGuards } from '@/core/router/guards'

export const appRoutes: RouteRecordRaw[] = [
  {
    path: '/',
    component: StorefrontLayout,
    children: [
      {
        path: '',
        name: 'storefront-home',
        component: () => import('@/features/catalog/presentation/pages/ProductListPage.vue'),
      },
      {
        path: 'products/:slug',
        name: 'product-detail',
        component: () => import('@/features/catalog/presentation/pages/ProductDetailPage.vue'),
      },
      {
        path: 'stores/:slug',
        name: 'vendor-storefront',
        component: () => import('@/features/vendors/presentation/pages/PublicStorefrontPage.vue'),
      },
      {
        path: 'cart',
        name: 'cart',
        component: () => import('@/features/cart/presentation/pages/CartPage.vue'),
      },
      {
        path: 'checkout',
        name: 'checkout',
        meta: { requiresAuth: true },
        component: () => import('@/features/orders/presentation/pages/CheckoutPage.vue'),
      },
      {
        path: 'orders',
        name: 'buyer-orders',
        meta: { requiresAuth: true },
        component: () => import('@/features/orders/presentation/pages/BuyerOrdersPage.vue'),
      },
      {
        path: 'wishlist',
        name: 'buyer-wishlist',
        meta: { requiresAuth: true },
        component: () => import('@/features/catalog/presentation/pages/WishlistPage.vue'),
      },
      {
        path: 'orders/:id',
        name: 'buyer-order-detail',
        meta: { requiresAuth: true },
        component: () => import('@/features/orders/presentation/pages/OrderDetailPage.vue'),
      },
      {
        path: 'seller/apply',
        name: 'vendor-onboarding',
        meta: { requiresAuth: true },
        component: () =>
          import('@/features/vendors/presentation/pages/VendorOnboardingPage.vue'),
      },
      {
        path: 'account',
        name: 'account',
        meta: { requiresAuth: true },
        component: () => import('@/features/auth/presentation/pages/AccountPage.vue'),
      },
      {
        path: 'auth/login',
        name: 'auth-login',
        meta: { guestOnly: true },
        component: () => import('@/features/auth/presentation/pages/LoginPage.vue'),
      },
      {
        path: 'auth/register',
        name: 'auth-register',
        meta: { guestOnly: true },
        component: () => import('@/features/auth/presentation/pages/RegisterPage.vue'),
      },
      {
        path: 'auth/forgot-password',
        name: 'auth-forgot-password',
        component: () => import('@/features/auth/presentation/pages/ForgotPasswordPage.vue'),
      },
      {
        path: 'auth/reset-password',
        name: 'auth-reset-password',
        component: () => import('@/features/auth/presentation/pages/ResetPasswordPage.vue'),
      },
      {
        path: 'auth/verify-email',
        name: 'auth-verify-email',
        component: () => import('@/features/auth/presentation/pages/VerifyEmailPage.vue'),
      },
      {
        path: 'forbidden',
        name: 'forbidden',
        component: () => import('@/features/auth/presentation/pages/ForbiddenPage.vue'),
      },
    ],
  },
  {
    path: '/seller',
    component: SellerDashboardLayout,
    meta: { requiresAuth: true, roles: ['seller'] },
    children: [
      {
        path: '',
        name: 'seller-home',
        component: () => import('@/features/seller/presentation/pages/SellerPortalHomePage.vue'),
      },
    ],
  },
  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAuth: true, roles: ['admin', 'staff'] },
    children: [
      {
        path: '',
        name: 'admin-home',
        component: () => import('@/features/admin/presentation/pages/AdminPortalHomePage.vue'),
      },
    ],
  },
]

export function createAppRouter() {
  const router = createRouter({
    history: createWebHistory(import.meta.env.BASE_URL),
    routes: appRoutes,
  })
  registerAuthGuards(router)
  return router
}
