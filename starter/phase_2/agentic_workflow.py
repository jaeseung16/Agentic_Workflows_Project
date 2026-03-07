# agentic_workflow.py

from workflow_agents.base_agents import ActionPlanningAgent, KnowledgeAugmentedPromptAgent, EvaluationAgent, RoutingAgent
import os
from dotenv import load_dotenv
import re

load_dotenv()
openai_api_key = os.getenv("OPENAI_API_KEY")

# load the product spec
product_spec_document = 'Product-Spec-Email-Router.txt'
product_spec = ""
try:
    with open(product_spec_document, 'r') as file:
        product_spec = file.read()
except Exception as e:
    print(f"Cannot load the product spec document: {e}")
    raise 

# Instantiate all the agents

# Action Planning Agent
knowledge_action_planning = (
    "Stories are defined from a product spec by identifying a "
    "persona, an action, and a desired outcome for each story. "
    "Each story represents a specific functionality of the product "
    "described in the specification. \n"
    "Features are defined by grouping related user stories. \n"
    "Tasks are defined for each story and represent the engineering "
    "work required to develop the product. \n"
    "A development Plan for a product contains all these components"
)
action_planning_agent = ActionPlanningAgent(openai_api_key=openai_api_key, knowledge=knowledge_action_planning)

# Product Manager - Knowledge Augmented Prompt Agent
persona_product_manager = "You are a Product Manager, you are responsible for defining the user stories for a product."
knowledge_product_manager = (
    "Stories are defined by writing sentences with a persona, an action, and a desired outcome. "
    "Each user story is a separate sentence starting with **As a [type of user]** and should be structured following this format, replacing only the parts surrounded by [ and ]:\n"
    "*****************************\n"
    "As a [type of user], I want [an action or feature] so that [description of benefit/value]."
    "*****************************\n"
    "\nWrite several stories for the product spec given below, where the personas are the different users of the product.\n"
    f"PRODUCT SPEC:\n{product_spec}\n"
)
product_manager_knowledge_agent = KnowledgeAugmentedPromptAgent(openai_api_key=openai_api_key, 
                                                                persona=persona_product_manager,
                                                                knowledge=knowledge_product_manager)

# Product Manager - Evaluation Agent
persona_product_manager_eval = "You are an evaluation agent that checks the answers of a product manager"
criteria_product_manager_eval = (
    "Each user story should be a sentence exactly following the structure below. No need to number individual stories:\n"
    "**As a [type of user], I want [an action or feature] so that [description of benefit/value].**"
)
product_manager_evaluation_agent = EvaluationAgent(openai_api_key=openai_api_key,
                                                   persona=persona_product_manager_eval, 
                                                   evaluation_criteria=criteria_product_manager_eval,
                                                   worker_agent=product_manager_knowledge_agent,
                                                   max_interactions=10)

# Program Manager - Knowledge Augmented Prompt Agent
persona_program_manager = "You are a Program Manager, you are responsible for defining the features for a product."
knowledge_program_manager = (
    "Features of a product are defined by organizing similar user stories into cohesive groups.\n"
    "Each feature should be specified by following this structure below, replacing only the parts surrounded by [ and ]:\n"
    "Feature Name: [a clear, concise title that identifies the capability]\n"
    "Description: [a brief explanation of what the feature does and its purpose]\n"
    "Key Functionality: [the specific capabilities or actions the feature provides]\n"
    "User Benefit: [how this feature creates value for the user]\n"
)
program_manager_knowledge_agent = KnowledgeAugmentedPromptAgent(openai_api_key=openai_api_key, 
                                                                persona=persona_program_manager,
                                                                knowledge=knowledge_program_manager)

# Program Manager - Evaluation Agent
persona_program_manager_eval = "You are an evaluation agent that checks the answers of other worker agents."
criteria_program_manager_eval = (
    "Each feature should these four fields only: Feature Name, Description, Key Functionality, and User Benefit. "
    "Each feature should be structured following the format below, replacing only the parts surrounded by [ and ] with at most one paragraph:\n"
    "Feature Name: [a clear, concise title that identifies the capability]\n"
    "Description: [a brief explanation of what the feature does and its purpose]\n"
    "Key Functionality: [the specific capabilities or actions the feature provides]\n"
    "User Benefit: [how this feature creates value for the user]\n"
)
program_manager_evaluation_agent = EvaluationAgent(openai_api_key=openai_api_key,
                                                   persona=persona_program_manager_eval, 
                                                   evaluation_criteria=criteria_program_manager_eval,worker_agent=program_manager_knowledge_agent,
                                                   max_interactions=10)

# Development Engineer - Knowledge Augmented Prompt Agent
persona_dev_engineer = "You are a Development Engineer, you are responsible for defining the development tasks for a product."
knowledge_dev_engineer = (
    "Development tasks are defined by identifying what needs to be built to implement each user story.\n"
    "Each task should be structured following the format below, replacing only the parts surrounded by [ and ]:\n"
    "Task ID: [a unique identifier for tracking purposes]\n"
    "Task Title: [brief description of the specific development work]\n"
    "Related User Story: [reference to the parent user story]\n"
    "Description: [detailed explanation of the technical work required]\n"
    "Acceptance Criteria: [specific requirements that must be met for completion]\n"
    "Estimated Effort: [time or complexity estimation]\n"
    "Dependencies: [any tasks that must be completed first]\n"
)
dev_engineer_knowledge_agent = KnowledgeAugmentedPromptAgent(openai_api_key=openai_api_key,
                                                             persona=persona_dev_engineer,
                                                             knowledge=knowledge_dev_engineer)

# Development Engineer - Evaluation Agent
persona_dev_engineer_eval = "You are an evaluation agent that checks the answers of other worker agents."
criteria_dev_engineer_eval = (
    "Each task should have these seven fields only: Task ID, Task Title, Related User Story, Description, Acceptance Criteria, Estimated Effort, and Dependencies. "
    "Each task should be structured exactly following the format below, replacing only the parts surrounded by [ and ] with at most one paragraph:\n"
    "Task ID: [a unique identifier for tracking purposes]\n"
    "Task Title: [brief description of the specific development work]\n"
    "Related User Story: [reference to the parent user story]\n"
    "Description: [detailed explanation of the technical work required]\n"
    "Acceptance Criteria: [specific requirements that must be met for completion]\n"
    "Estimated Effort: [time or complexity estimation]\n"
    "Dependencies: [any tasks that must be completed first]\n"
)
dev_engineer_evaluation_agent = EvaluationAgent(openai_api_key=openai_api_key,
                                                persona=persona_dev_engineer_eval, 
                                                evaluation_criteria=criteria_dev_engineer_eval,
                                                worker_agent=dev_engineer_knowledge_agent,
                                                max_interactions=10)

# Routing Agent
agents = [
    {
        "name": "Product Manager",
        "description": "Responsible for defining product personas and user stories.",
        "func": lambda x: product_manager_support_function(x)
    },
    {
        "name": "Program Manager",
        "description": "Responsible for defining the features for a product by grouping related user stories",
        "func": lambda x: program_manager_support_function(x)
    },
    {
        "name": "Development Engineer",
        "description": "Responsible for defining development tasks.",
        "func": lambda x: development_engineer_support_function(x)
    },
]
routing_agent = RoutingAgent(openai_api_key=openai_api_key, agents=agents)

# Job function persona support functions
def product_manager_support_function(query):
    response = product_manager_knowledge_agent.respond(query)
    evaluation_response = product_manager_evaluation_agent.evaluate(query, initial_worker_response=response)
    return evaluation_response["final_response"]

def program_manager_support_function(query):
    response = program_manager_knowledge_agent.respond(query)
    evaluation_response = program_manager_evaluation_agent.evaluate(query, initial_worker_response=response)
    return evaluation_response["final_response"]

def development_engineer_support_function(query):
    response = dev_engineer_knowledge_agent.respond(query)
    evaluation_response = dev_engineer_evaluation_agent.evaluate(query, initial_worker_response=response)
    return evaluation_response["final_response"]

# Run the workflow

print("\n*** Workflow execution started ***\n")
# Workflow Prompt
workflow_prompt = (
    "Create a workflow to definie product personas and user stories, to define product features, and to define developement tasks."
    "The description of each step in the workflow should indicate the type of works." 
    "For example: Define product personas and user stroies"
) 
print(f"Task to complete in this workflow, workflow prompt = {workflow_prompt}")

print("\nDefining workflow steps from the workflow prompt")
steps = action_planning_agent.extract_steps_from_prompt(workflow_prompt)
completed_steps = dict()

pattern = r"^\d+\.\s([^:].+)"
for step in steps:
    print(f"\n{'='*50}\nEXECUTING:\n{step}")
    input_prompt = step
    match = re.search(pattern, step)
    if match is not None:
        input_prompt = match.group(1)

    result = routing_agent.route(user_input=input_prompt)
    print(f"\nRESULT:\n{result}\n{'='*50}\n")

    completed_steps[input_prompt] = result

print(f"\n{'*'*50}\nFINAL OUTPUT\n{'*'*50}")
for key in completed_steps:
    print(f"\n{key.upper()}\n\n{completed_steps[key]}\n")