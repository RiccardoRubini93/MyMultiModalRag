#!/usr/bin/env python
"""
End-to-End Multimodal RAG Test Script (Interactive)

This script verifies the complete pipeline:
1. Ingests a multimodal document (image/PDF) using MinerU.
2. Performs RAG queries requiring visual understanding.
3. Provides an interactive chat interface.
"""

import os
import argparse
import asyncio
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent))

from lightrag.llm.openai import openai_complete_if_cache, openai_embed
from lightrag.utils import EmbeddingFunc, logger, set_verbose_debug
from raganything import RAGAnything, RAGAnythingConfig
from dotenv import load_dotenv

load_dotenv(dotenv_path=".env", override=False)

# Constants
EMBEDDING_MODEL = "text-embedding-3-large"
EMBEDDING_DIM = 3072
LLM_MODEL = "gpt-4o-mini"
VISION_MODEL = "gpt-4o"
LOG_FILE = "raganything_example.log"

def configure_logging(verbose: bool = False):
    """
    Configure logging to both terminal and file.
    
    Args:
        verbose: If True, show INFO logs. If False, only show ERRORs.
    """
    # Set Loguru level based on verbosity
    try:
        from loguru import logger
        logger.remove()
        logger.add(sys.stderr, level="INFO" if verbose else "ERROR")
    except ImportError:
        pass
    
    # Create a custom logger
    log = logging.getLogger()
    
    # Force clean all handlers from root logger (including those added by libraries)
    log.handlers = []
    
    log.setLevel(logging.INFO)

    # Clear existing handlers
    if log.hasHandlers():
        log.handlers.clear()

    # Formatter
    formatter = logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")

    # File Handler
    file_handler = logging.FileHandler(LOG_FILE, mode='a', encoding='utf-8')
    file_handler.setFormatter(formatter)
    log.addHandler(file_handler)

    # Stream Handler (Terminal)
    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)
    
    # Set level based on verbosity
    log_level = logging.INFO if verbose else logging.ERROR
    stream_handler.setLevel(log_level)
    log.addHandler(stream_handler)

    # Silence specific noisy loggers if not verbose
    target_level = logging.INFO if verbose else logging.ERROR
    logging.getLogger("lightrag").setLevel(target_level)
    logging.getLogger("raganything").setLevel(target_level)
    logging.getLogger("httpx").setLevel(target_level)
    logging.getLogger("openai").setLevel(target_level)
    logging.getLogger("huggingface_hub").setLevel(target_level)

    # Use print for user-facing info since logging is now filtered
    # print(f"✅ Logging initialized. Output will be saved to: {LOG_FILE}")

def log_model_usage(model_name: str, input_text: str):
    """Log model usage estimates."""
    est_tokens = len(input_text) // 4  # Rough estimate
    logging.info(f"🤖 Calling Model: {model_name} | Est. Input Tokens: ~{est_tokens}")

async def run_e2e_test(file_path: str, api_key: str, verbose: bool = False, base_url: str = None):
    configure_logging(verbose=verbose)
    print(f"🧪 Starting E2E Multimodal RAG Test for: {file_path}")
    logging.info(f"🧪 Starting E2E Multimodal RAG Test for: {file_path}")
    logging.info(f"📐 Configuration: Embedding={EMBEDDING_MODEL} ({EMBEDDING_DIM}d), LLM={LLM_MODEL}, Vision={VISION_MODEL}")
    
    # 1. Configuration
    working_dir = "./rag_storage_e2e"
    config = RAGAnythingConfig(
        working_dir=working_dir,
        parser="mineru",
        parse_method="auto",
        enable_image_processing=True,
        enable_table_processing=True, 
        enable_equation_processing=True
    )
    
    # 2. Model Functions
    async def llm_model_func(prompt, system_prompt=None, history_messages=[], **kwargs):
        log_model_usage(LLM_MODEL, prompt)
        return await openai_complete_if_cache(
            LLM_MODEL, prompt, system_prompt=system_prompt, 
            history_messages=history_messages, api_key=api_key, base_url=base_url, **kwargs
        )

    async def vision_model_func(prompt, system_prompt=None, history_messages=[], image_data=None, messages=None, **kwargs):
        log_model_usage(VISION_MODEL, prompt if prompt else "Multimodal Content")
        if messages:
             return await openai_complete_if_cache(
                VISION_MODEL, "", system_prompt=None, history_messages=[], messages=messages,
                api_key=api_key, base_url=base_url, **kwargs
            )
        elif image_data:
             return await openai_complete_if_cache(
                VISION_MODEL, "", system_prompt=None, history_messages=[], 
                messages=[
                    {"role": "user", "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_data}"}}
                    ]}
                ],
                api_key=api_key, base_url=base_url, **kwargs
            )
        else:
             return await llm_model_func(prompt, system_prompt, history_messages, **kwargs)

    embedding_func = EmbeddingFunc(
        embedding_dim=EMBEDDING_DIM,
        max_token_size=8192,
        func=lambda texts: openai_embed(
            texts, model=EMBEDDING_MODEL,
            api_key=api_key, base_url=base_url
        )
    )

    # 3. Initialize RAG
    print("🔄 Initializing RAGAnything...")
    logging.info("🔄 Initializing RAGAnything...")
    # Explicitly pass embedding_dim to LightRAG via lightrag_kwargs to avoid 1024 default mismatch
    rag = RAGAnything(
        config=config,
        llm_model_func=llm_model_func,
        vision_model_func=vision_model_func,
        embedding_func=embedding_func
    )

    # Force logging configuration again to remove handlers added by RAGAnything/libraries
    configure_logging(verbose=verbose)

    # 4. Ingestion
    if os.path.exists(file_path):
        print("📂 Ingesting document (this may take a while)...")
        logging.info("📂 Ingesting document (this may take a while)...")
        await rag.process_document_complete(
            file_path=file_path, 
            output_dir="./test_output_e2e", 
            parse_method="auto"
        )
        print("✅ Ingestion complete!")
        logging.info("✅ Ingestion complete!")
    else:
        logging.warning(f"File {file_path} not found. Skipping ingestion, assuming data is already in {working_dir}...")

    # 5. Interactive Chat Loop
    print("\n" + "="*50)
    print("💬 Interactive Multimodal RAG Chat")
    print("Type 'exit' or 'quit' to stop.")
    print("="*50 + "\n")

    while True:
        try:
            user_input = input("\n[You]: ").strip()
            if user_input.lower() in ['exit', 'quit']:
                print("Goodbye!")
                break
            
            if not user_input:
                continue

            # Log the question
            logging.info(f"❓ User Query: {user_input}")
            
            # Execute query
            print("Thinking...")
            result = await rag.aquery(user_input, mode="hybrid")
            
            # Print and log answer
            print(f"\n[AI]: {result}")
            logging.info(f"💡 AI Answer: {result}")

        except KeyboardInterrupt:
            print("\nInterrupted. Exiting...")
            break
        except Exception as e:
            logging.error(f"Error during query: {e}")
            print(f"❌ Error: {e}")

def main():
    parser = argparse.ArgumentParser(description="E2E Multimodal RAG Test (Interactive)")
    parser.add_argument("--file", required=True, help="Path to input file")
    parser.add_argument("--force", action="store_true", help="Force clean run by deleting storage and output directories")
    parser.add_argument("--verbose", action="store_true", help="Show verbose logs (INFO/WARNING). Default is ERROR only.")
    args = parser.parse_args()

    # Handle force flag
    if args.force:
        import shutil
        dirs_to_clean = ["./rag_storage_e2e", "./test_output_e2e"]
        print("⚠️  Force flag detected. Cleaning up previous run data...")
        for d in dirs_to_clean:
            if os.path.exists(d):
                try:
                    shutil.rmtree(d)
                    print(f"   Deleted: {d}")
                except Exception as e:
                    print(f"   Failed to delete {d}: {e}")
        
        # Also remove the log file if it exists
        if os.path.exists(LOG_FILE):
             try:
                os.remove(LOG_FILE)
                print(f"   Deleted: {LOG_FILE}")
             except Exception as e:
                print(f"   Failed to delete {LOG_FILE}: {e}")
        print("✅ Cleanup complete.")

    api_key = os.getenv("LLM_BINDING_API_KEY")
    if not api_key:
        print("❌ Error: LLM_BINDING_API_KEY not set in .env")
        return

    # No need to call configure_logging here, it's called inside run_e2e_test
    asyncio.run(run_e2e_test(args.file, api_key, verbose=args.verbose))

if __name__ == "__main__":
    main()
