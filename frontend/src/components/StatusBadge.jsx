const COLORS = {
  draft: "gray",
  submitted: "blue",
  under_review: "blue",
  documents_pending: "amber",
  approved: "green",
  enrolled: "green",
  rejected: "red",
  waitlisted: "amber",
  pending: "amber",
  verified: "green",
  paid: "green",
  failed: "red",
  queued: "gray",
  sent: "green",
};

export default function StatusBadge({ status }) {
  const color = COLORS[status] || "gray";
  return <span className={`badge badge-${color}`}>{status.replace(/_/g, " ")}</span>;
}
