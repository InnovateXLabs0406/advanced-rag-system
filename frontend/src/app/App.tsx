import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppRoutes } from "./AppRoutes";

const queryClient = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000, retry: 1 } } });

function App() { return <QueryClientProvider client={queryClient}><AppRoutes /></QueryClientProvider>; }

export default App;
