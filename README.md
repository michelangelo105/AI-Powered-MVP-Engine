How to Run the Application

1. **Install Dependencies**
   Install all required packages using the following command:
   `pip install -r requirements.txt`

2. **Start FastAPI Applications**
   This project includes two FastAPI apps. Run each one in a separate terminal:
   `uvicorn app:app --reload --port <your_desired_port>`
   `uvicorn app2:app --reload --port <your_desired_port>`
   Replace `<your_desired_port>` with the port number you prefer.

3. **Configure Prometheus**

* Update your `prometheus.yml` file to include the target FastAPI endpoints.
* Start Prometheus by running:
  `prometheus.exe --config.file=prometheus.yml`

4. **Set Up Grafana**

* Configure your dashboards in Grafana.
* Obtain your Grafana API key.

5. **Install and Set Up Ollama**
   Download and install Ollama, then pull the LLaMA 3 model:
   `ollama pull llama3`

6. **Configure Application Settings**
   Open the `config.yml` file and set the following values:

* Prometheus URL
* Grafana URL
* Gemini API Key
* Grafana API Key

7. **Run the MCP Server**
   Launch the MCP server using:
   `uvicorn mcp_api:app --reload --port <your_desired_port>`
   
8. **Start the REACT app**
   Start the Frontend in the command prompt using:
   `npm start`
   
