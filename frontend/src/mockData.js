// frontend/src/mockData.js
// Mock data matching CONTRACT.md §3 — Canonical Result JSON Schema.
// Owner: Frontend team (day-1 development stub).

const mockResult = {
  candidate_name: "Priya Sharma",
  target_role: "Machine Learning Engineer",
  summary:
    "Priya has strong foundations in Python and SQL from her data analyst background but lacks hands-on experience with ML frameworks, deep learning, and MLOps tooling required for the ML Engineer role. A focused 47-hour pathway bridges these gaps, prioritizing PyTorch and model deployment skills.",
  hours_saved: 34,

  skill_gaps: [
    {
      skill: "PyTorch",
      have: "none",
      need: "advanced",
      gap: "large",
      priority: "critical",
    },
    {
      skill: "MLOps & Model Deployment",
      have: "none",
      need: "intermediate",
      gap: "large",
      priority: "critical",
    },
    {
      skill: "Scikit-learn",
      have: "beginner",
      need: "advanced",
      gap: "medium",
      priority: "high",
    },
    {
      skill: "Deep Learning Theory",
      have: "none",
      need: "intermediate",
      gap: "large",
      priority: "high",
    },
    {
      skill: "Data Versioning (DVC)",
      have: "none",
      need: "intermediate",
      gap: "medium",
      priority: "medium",
    },
  ],

  pathway: [
    {
      order: 1,
      title: "Classical ML with Scikit-learn",
      duration_hours: 8,
      level: "intermediate",
      addresses: "Scikit-learn",
      priority: "high",
      reasoning:
        "Priya has basic Scikit-learn exposure from her analyst work. Solidifying this foundation first provides the supervised-learning mental model needed before moving into deep learning frameworks.",
    },
    {
      order: 2,
      title: "Deep Learning Fundamentals",
      duration_hours: 10,
      level: "beginner",
      addresses: "Deep Learning Theory",
      priority: "high",
      reasoning:
        "Understanding backpropagation, loss functions, and neural network architectures is a prerequisite for effective PyTorch usage. Placing this before PyTorch avoids treating the framework as a black box.",
    },
    {
      order: 3,
      title: "PyTorch End-to-End",
      duration_hours: 14,
      level: "intermediate",
      addresses: "PyTorch",
      priority: "critical",
      reasoning:
        "PyTorch is the team's primary framework and the largest skill gap. With deep learning theory covered, Priya can now focus on tensor operations, custom datasets, training loops, and model evaluation.",
    },
    {
      order: 4,
      title: "ML Model Deployment with FastAPI & Docker",
      duration_hours: 10,
      level: "intermediate",
      addresses: "MLOps & Model Deployment",
      priority: "critical",
      reasoning:
        "The role requires shipping models to production. This module covers containerization, serving models behind an API, and basic CI/CD — directly addressing the MLOps gap after Priya can build models.",
    },
    {
      order: 5,
      title: "Data Versioning with DVC",
      duration_hours: 5,
      level: "beginner",
      addresses: "Data Versioning (DVC)",
      priority: "medium",
      reasoning:
        "DVC is used by the team for experiment tracking. Placing this last lets Priya focus on core competencies first, and DVC is relatively quick to pick up once the ML workflow is understood.",
    },
  ],
};

export default mockResult;
