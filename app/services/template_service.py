import os
from jinja2 import Environment, FileSystemLoader, select_autoescape


class TemplateService:
    _instance = None

    def __new__(cls, *args, **kwargs):

        if not cls._instance:
            cls._instance = super(TemplateService, cls).__new__(cls)
        return cls._instance

    def __init__(self, template_dir="app/templates"):

        if not hasattr(self, "env"):
            self.env = Environment(
                loader=FileSystemLoader(template_dir),
                autoescape=select_autoescape(["html"]),
            )

    def render_template(self, template_name, context) -> str:
        """
        Renders the specified HTML template using the provided context dictionary.
        """
        try:
            template = self.env.get_template(template_name)
            return template.render(**context)
        except Exception as e:
            print(f"Error rendering template '{template_name}': {e}")
            raise
