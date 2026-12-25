# Java, Python, service, and platform coverage

The server-code job already covers Java and Python fundamentals and has a curated
framework catalog for Spring Boot, Spring MVC, Spring Data, Maven, Gradle,
NumPy, pandas, scikit-learn, FastAPI, Django, and pytest.

The curated catalog is a learning contract, not proof that every framework has
been implemented. The next generation phase must publish one tested lesson per
unused curated topic and record stable `topic.id` metadata.

Docker and Kubernetes are tracked separately because they require a different
runtime boundary. A deterministic lesson can model image layers, service
boundaries, deployment configuration, probes, rollout decisions, and failure
evidence. A real Docker/Kubernetes capstone must additionally validate image
builds, manifests, networking, security, and cleanup in an isolated environment.

Service-layer coverage is split into:

- Java: Spring Boot, MVC, Data, build lifecycle, and dependency management.
- Python: FastAPI, Django, data preparation, ML pipelines, and pytest.
- Platform: Docker and Kubernetes concepts plus deployment capstones.

No lesson should claim production framework or cluster experience from a
framework-free conceptual model alone.
