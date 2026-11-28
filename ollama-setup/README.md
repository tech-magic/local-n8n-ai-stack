# Customizing Ollama

1. Add the below **System** Environment Variables

##### MacOS
```bash
# Run this once in your terminal, then restart the Ollama App
launchctl setenv OLLAMA_KEEP_ALIVE	-1
launchctl setenv OLLAMA_NUM_PARALLEL 8
launchctl setenv OLLAMA_KV_CACHE_TYPE "q4_0"
```

##### Windows

```bat
:: Set model to stay in memory indefinitely
setx OLLAMA_KEEP_ALIVE "-1" /M

:: Allow 8 parallel requests
setx OLLAMA_NUM_PARALLEL "8" /M

:: Use quantized KV cache
setx OLLAMA_KV_CACHE_TYPE "q4_0" /M
```

2. Restart Ollama Manually

3. Navigate in a terminal where this README.md is. Run below commands. 

```bash
# `Modelfile` refers to the customized ollama model config file 
# located in the same folder where this README.md is.
ollama create llama3-fast -f Modelfile

ollama ls

ollama run llama3-fast

ollama ps
```