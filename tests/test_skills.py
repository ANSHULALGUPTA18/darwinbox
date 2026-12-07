import pytest

from matcher.skills import adjacent_to, extract_skills, implied_by, normalise_custom


@pytest.mark.parametrize("text, skill", [
    ("Deployed on k8s with Helm", "Kubernetes"),
    ("Built services in Golang", "Go"),
    ("Wrote services in Go and Python", "Go"),
    ("Experience with C++ and C#", "C++"),
    ("Experience with C++ and C#", "C#"),
    ("Backend in Node.js and Express", "Node.js"),
    ("ASP.NET Core APIs", ".NET"),
    ("Used postgres for storage", "PostgreSQL"),
    ("Set up CI / CD pipelines", "CI/CD"),
    ("Analysis in R and Python", "R"),
    ("Strong in sklearn", "scikit-learn"),
])
def test_aliases(text, skill):
    assert skill in extract_skills(text)


@pytest.mark.parametrize("text, skill", [
    ("I'm a go-to person for incidents", "Go"),
    ("Led the go-live for 3 customers", "Go"),
    ("Happy to go through the details", "Go"),
    ("Worked in R&D for two years", "R"),
    ("Priya R. Sharma", "R"),
    ("Javascript developer", "Java"),
    ("I react quickly to feedback", "React"),
    ("I excel at stakeholder work", "Excel"),
    ("the rest of the team", "REST APIs"),
])
def test_no_false_positives(text, skill):
    assert skill not in extract_skills(text)


def test_implications_follow_chains():
    implied = implied_by({"PyTorch"})
    assert implied["Deep Learning"] == "PyTorch"
    assert implied["Machine Learning"] == "Deep Learning"


def test_adjacent():
    assert adjacent_to("GCP", {"AWS", "Python"}) == ["AWS"]
    assert adjacent_to("GCP", {"Python"}) == []


def test_custom_skills_are_normalised():
    assert normalise_custom("k8s, Salesforce, salesforce,  ,Workday") == ["Kubernetes", "Salesforce", "Workday"]


def test_custom_skill_is_extracted():
    assert "Salesforce" in extract_skills("5 years as a Salesforce admin", ["Salesforce"])
