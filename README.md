COMMANDS :

  * To run backend :
    
      cd ~/isl_translator/app/backend
      source venv/bin/activate                    ---------> to activate virtual environment  
      pip install -r requirements.txt             ---------> only for first time
      uvicorn server:app --reload --port 8001     ---------> run server

  * To check backend :

      http://127.0.0.1:8001/api/health           ----------> to know the status 
      http://127.0.0.1:8001/docs#/

  * To run fronted :

      cd ~/isl_translator/app/frontend
      npm install                                ---------> only for first time
      npm start

  * To ckeck frontend :

      http://localhost:3000
