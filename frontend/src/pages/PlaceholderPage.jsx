import { ArrowLeft, Construction, Layers3 } from "lucide-react";
import { Link } from "react-router-dom";

export default function PlaceholderPage({ title, description, notFound = false }) {
  return <div className="placeholder-page page-enter" data-testid={`placeholder-${title.toLowerCase().replaceAll(" ", "-")}`}><span className="placeholder-icon"><Construction size={30} /></span><p className="eyebrow">{notFound ? "NAVIGATION" : "PHASE 2 ROADMAP"}</p><h2>{title}</h2><p>{description}</p><div className="phase-message" data-testid="phase-placeholder-message"><Layers3 size={18} />{notFound ? "This route is not available." : "Coming in the next development phase."}</div><Link to="/" data-testid="return-to-overview-link"><ArrowLeft size={16} /> Return to overview</Link></div>;
}