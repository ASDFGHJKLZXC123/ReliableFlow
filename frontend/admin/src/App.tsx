import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { ApiKeyProvider } from './contexts/ApiKeyContext.tsx'
import Layout from './components/Layout.tsx'
import QueueOverview from './pages/QueueOverview.tsx'
import JobsList from './pages/JobsList.tsx'
import JobDetail from './pages/JobDetail.tsx'
import WebhookEndpoints from './pages/WebhookEndpoints.tsx'
import Deliveries from './pages/Deliveries.tsx'
import DeadLetter from './pages/DeadLetter.tsx'
import Schedules from './pages/Schedules.tsx'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 15_000,
    },
  },
})

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ApiKeyProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Layout />}>
              <Route index element={<QueueOverview />} />
              <Route path="jobs" element={<JobsList />} />
              <Route path="jobs/:id" element={<JobDetail />} />
              <Route path="webhook-endpoints" element={<WebhookEndpoints />} />
              <Route path="deliveries" element={<Deliveries />} />
              <Route path="dead-letter" element={<DeadLetter />} />
              <Route path="schedules" element={<Schedules />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </ApiKeyProvider>
    </QueryClientProvider>
  )
}
