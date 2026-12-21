import { Navigate, useLocation } from 'react-router-dom';

/**
 * The Form 122A-2 page is the Means test wizard step now (DIG-623). Its old address opens the
 * step, and keeps a `#line-43`, which a plain <Navigate to> would drop.
 */
export function MeansTestRedirect() {
  const { hash } = useLocation();
  return <Navigate to={`/intake?step=means_test${hash}`} replace />;
}
