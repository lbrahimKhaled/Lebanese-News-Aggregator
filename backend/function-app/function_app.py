import azure.functions as func
from crawler_function import bp as crawler_bp

app = func.FunctionApp()
app.register_functions(crawler_bp)
