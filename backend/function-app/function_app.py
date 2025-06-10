import azure.functions as func
from aggregator_function import bp as aggregator_bp
from claims_aggregator_function import bp as claims_aggregator_bp
from crawler_function import bp as crawler_bp

app = func.FunctionApp()
app.register_functions(crawler_bp)
app.register_functions(aggregator_bp)
app.register_functions(claims_aggregator_bp)
