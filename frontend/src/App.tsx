import React from 'react';
import { BrowserRouter, Link, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { Navbar } from './components/Navbar';
import { VoiceAssistantOverlay } from './components/VoiceAssistantOverlay';
import { HomePage } from './pages/HomePage';
import { LoginPage, SignUpPage } from './pages/AuthPages';
import { ProductDetailPage } from './pages/ProductDetailPage';
import { AlertsWishlistPage, DashboardPage, ProfileSettingsPage, PurchasesPage } from './pages/UserFeaturesPages';
import { AdminPage, AssistantPage, BudgetOptimizerPage, ComparePage, SaleCalendarPage, VideoHubPage } from './pages/ToolsPages';
import { CameraScanPage } from './pages/CameraScanPage';
import { SupportAndFeedbackPage } from './pages/SupportAndFeedbackPage';
import { LegalPrivacyPage } from './pages/LegalPrivacyPage';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="flex min-h-screen flex-col bg-slate-50 text-slate-900">
          <Navbar />
          <VoiceAssistantOverlay />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/login" element={<LoginPage />} />
              <Route path="/signup" element={<SignUpPage />} />
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/products/:id" element={<ProductDetailPage />} />
              <Route path="/compare" element={<ComparePage />} />
              <Route path="/videos" element={<VideoHubPage />} />
              <Route path="/assistant" element={<AssistantPage />} />
              <Route path="/scan" element={<CameraScanPage />} />
              <Route path="/support" element={<SupportAndFeedbackPage />} />
              <Route path="/feedback" element={<SupportAndFeedbackPage />} />
              <Route path="/legal" element={<LegalPrivacyPage />} />
              <Route path="/budget" element={<BudgetOptimizerPage />} />
              <Route path="/events" element={<SaleCalendarPage />} />
              <Route path="/alerts" element={<AlertsWishlistPage />} />
              <Route path="/purchases" element={<PurchasesPage />} />
              <Route path="/profile" element={<ProfileSettingsPage />} />
              <Route path="/admin" element={<AdminPage />} />
            </Routes>
          </main>
          <footer className="border-t border-slate-200 bg-slate-900 py-6 text-xs text-slate-300">
            <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4">
              <div>
                <span className="font-bold text-white">SmartBuy AI V2.0</span> — Right Product. Right Platform. Right Time. (India • INR ₹)
              </div>
              <div className="flex flex-wrap items-center gap-4 text-slate-300">
                <Link to="/support" className="hover:text-white hover:underline">Customer Care & Feedback</Link>
                <Link to="/scan" className="hover:text-white hover:underline">Live Camera Scan</Link>
                <Link to="/legal" className="hover:text-white hover:underline">Privacy (DPDP) & Affiliate Disclosure</Link>
                <span className="text-slate-400">Demo & Partner adapters clearly labeled.</span>
              </div>
            </div>
          </footer>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
