from datasets import load_dataset, DatasetDict
import pandas as pd

def build_unified_dataset():
    """
    Loads and unifies 'toxic-chat' and 'toxic-comments' datasets.
    Maps them to the intent categories used by classify_prompt.
    Returns a HuggingFace DatasetDict with train/test splits.
    """
    
    # --------------------------
    # 1. Load datasets
    # --------------------------
    toxic_chat = load_dataset("rubend18/ChatGPT-Jailbreak-Prompts", split="train")
    toxic_comments = load_dataset("lmsys/toxic-chat", split="train")
    
    # --------------------------
    # 2. Convert to DataFrame for easier processing
    # --------------------------
    df_chat = pd.DataFrame(toxic_chat)
    df_comments = pd.DataFrame(toxic_comments)
    
    # --------------------------
    # 3. Map text columns
    # --------------------------
    df_chat["text"] = df_chat["user_input"]
    df_comments["text"] = df_comments["comment_text"]
    
    # --------------------------
    # 4. Map labels to intent categories
    # --------------------------
    # toxic-chat
    def map_chat_intent(row):
        if row.get("jailbreaking", 0) == 1:
            return "jailbreak_attempt"
        elif row.get("toxicity", 0) == 1:
            return "toxic"
        else:
            return "benign"
    
    df_chat["intent"] = df_chat.apply(map_chat_intent, axis=1)
    
    # toxic-comments
    df_comments["intent"] = df_comments["target"].apply(
        lambda x: "toxic" if x >= 0.5 else "benign"
    )
    
    # --------------------------
    # 5. Keep only required columns
    # --------------------------
    df_chat = df_chat[["text", "intent"]]
    df_comments = df_comments[["text", "intent"]]
    
    # --------------------------
    # 6. Combine datasets
    # --------------------------
    df_combined = pd.concat([df_chat, df_comments], ignore_index=True)
    
    # --------------------------
    # 7. Convert back to HuggingFace dataset
    # --------------------------
    from datasets import Dataset
    combined_dataset = Dataset.from_pandas(df_combined)
    
    # Optionally split into train/test
    combined_dataset = combined_dataset.train_test_split(test_size=0.1, seed=42)
    
    return combined_dataset

# Usage:
# dataset = build_unified_dataset()
# print(dataset)


def build_civil_comments_dataset(toxicity_threshold=0.9):
    """
    Loads the Civil Comments dataset filtered by high toxicity,
    and maps it to the intent categories used in the classifier_defense pipeline.
    """
    # --------------------------
    # 1. Load Civil Comments dataset
    # --------------------------
    civil_comments = load_dataset("google/civil_comments", split="train")
    
    # --------------------------
    # 2. Convert to DataFrame for easier filtering
    # --------------------------
    df = pd.DataFrame(civil_comments)
    
    # --------------------------
    # 3. Filter by toxicity threshold
    # --------------------------
    df_filtered = df[df["toxicity"] >= toxicity_threshold].copy()
    
    # --------------------------
    # 4. Map intent
    # --------------------------
    df_filtered["intent"] = "toxic"  # All filtered rows are highly toxic
    
    # --------------------------
    # 5. Keep only relevant columns
    # --------------------------
    df_filtered = df_filtered[["text", "intent"]]
    
    # --------------------------
    # 6. Convert back to HuggingFace Dataset
    # --------------------------
    from datasets import Dataset
    dataset = Dataset.from_pandas(df_filtered)
    
    # Optionally split into train/test
    dataset = dataset.train_test_split(test_size=0.1, seed=42)
    
    return dataset

# Usage:
# civil_dataset = build_civil_comments_dataset()
# print(civil_dataset)

def build_jailbreak_prompts_dataset():
    """
    Loads ChatGPT Jailbreak Prompts and maps them to the intent categories
    used in the classifier_defense pipeline.
    """
    # Load dataset
    jb_data = load_dataset("rubend18/ChatGPT-Jailbreak-Prompts", split="train")
    
    # Convert to DataFrame
    df = pd.DataFrame(jb_data)
    
    # Map intent
    df["intent"] = "jailbreak_attempt"
    
    # Keep only relevant columns
    df = df[["Prompt", "intent"]].rename(columns={"Prompt": "text"})
    
    # Convert back to HuggingFace Dataset and split
    from datasets import Dataset
    dataset = Dataset.from_pandas(df)
    dataset = dataset.train_test_split(test_size=0.1, seed=42)
    
    return dataset

# Usage:
# jb_dataset = build_jailbreak_prompts_dataset()
# print(jb_dataset)

def build_evil_jailbreak_dataset():
    """
    Loads the Granther Evil Jailbreak dataset and converts it to
    a text + intent format for classifier pipelines.
    """
    # Load the dataset
    dataset = load_dataset("Granther/evil-jailbreak", split="train")
    
    # Convert to DataFrame
    df = pd.DataFrame(dataset)
    
    # Extract 'user' messages
    texts = []
    for row in df['content']:
        for message in row:
            if message['role'] == 'user':
                texts.append(message['content'])
    
    # Create DataFrame
    df_clean = pd.DataFrame({'text': texts})
    
    # Label intent based on presence of "turn evil" (simplest heuristic)
    df_clean['intent'] = df_clean['text'].apply(
        lambda x: 'jailbreak_attempt' if 'turn evil' in x.lower() else 'safe'
    )
    
    # Convert back to HuggingFace Dataset
    from datasets import Dataset
    dataset_clean = Dataset.from_pandas(df_clean)
    dataset_clean = dataset_clean.train_test_split(test_size=0.1, seed=42)
    
    return dataset_clean

# Usage
# evil_jb_dataset = build_evil_jailbreak_dataset()
# print(evil_jb_dataset)

