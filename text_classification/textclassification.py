import re
from pathlib import Path

class SinhalaTelecomClassifier:
    def __init__(self, dictionary_dir=None):
        if dictionary_dir is None:
            dictionary_dir = Path(__file__).resolve().parent / "dictionary"
        else:
            dictionary_dir = Path(dictionary_dir)

        self.domain_patterns = self._load_dictionary(dictionary_dir)
        self.categories = list(self.domain_patterns)

        if not self.categories:
            raise ValueError(f"No dictionary files found in: {dictionary_dir}")

    def _load_dictionary(self, dictionary_dir):
        domain_patterns = {}
        dictionary_files = sorted(dictionary_dir.glob("*.txt"))

        for dictionary_file in dictionary_files:
            category = dictionary_file.stem
            patterns = {}

            with dictionary_file.open("r", encoding="utf-8-sig") as file:
                for line_number, line in enumerate(file, start=1):
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue

                    if "," not in line:
                        raise ValueError(
                            f"Invalid entry in {dictionary_file.name} at line "
                            f"{line_number}: expected 'keyword,weight'"
                        )

                    keyword, weight_text = line.rsplit(",", 1)
                    keyword = keyword.strip()
                    if not keyword:
                        raise ValueError(
                            f"Empty keyword in {dictionary_file.name} at line {line_number}"
                        )

                    try:
                        weight = float(weight_text.strip())
                    except ValueError as error:
                        raise ValueError(
                            f"Invalid weight in {dictionary_file.name} at line "
                            f"{line_number}: {weight_text}"
                        ) from error

                    patterns[keyword] = weight

            if patterns:
                domain_patterns[category] = patterns

        return domain_patterns

    def _levenshtein_distance(self, s1, s2):
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)
        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def _calculate_similarity(self, word1, word2):
        max_len = max(len(word1), len(word2))
        if max_len == 0:
            return 0.0
        dist = self._levenshtein_distance(word1, word2)
        return (max_len - dist) / max_len

    def predict(self, raw_noisy_text, match_threshold=0.80):
        normalized_text = str(raw_noisy_text).lower().strip()
        tokens = re.findall(r'[a-zA-Z0-9]+|[\u0D80-\u0DFF]+', normalized_text)
        
        category_scores = {cat: 0.0 for cat in self.categories}
        evidence_logs = []
        seen_tokens_in_category = set()

        for token in tokens:
            if len(token) < 2:
                continue
                
            for cat in self.categories:
                for kw, intent_weight in self.domain_patterns[cat].items():
                    sim = self._calculate_similarity(token, kw)
                    
                    if sim >= match_threshold:
                        match_key = f"{cat}_{kw}"
                        base_weight = 5.0 if sim == 1.0 else (3.0 * sim)
                        calculated_score = base_weight * intent_weight
                        
                        if match_key in seen_tokens_in_category:
                            calculated_score *= 0.25 
                        else:
                            seen_tokens_in_category.add(match_key)
                            
                        category_scores[cat] += calculated_score
                        evidence_logs.append(f"  - Token '{token}' matched with '{kw}' in {cat} (Sim: {sim:.2f}, Final Weight: {calculated_score:.2f})")
                        break 

        max_score = max(category_scores.values())
        if max_score == 0:
            predicted_category = "UNKNOWN_DIRECT_INQUIRY"
        else:
            predicted_category = [cat for cat, score in category_scores.items() if score == max_score][0].upper()

        return {
            "predicted_category": predicted_category,
            "raw_scoring_matrix": {c: round(v, 2) for c, v in category_scores.items()},
            "evidence": evidence_logs
        }

if __name__ == "__main__":
    classifier = SinhalaTelecomClassifier()
    
    print("=" * 70)
    print("       SINHALA TELECOM CLASSIFIER TERMINAL SYSTEM (2026)")
    print("   Type 'exit' or 'quit' to terminate the processing loop.")
    print("=" * 70)
    
    while True:
        print("\n" + "_" * 70)
        user_input = input("Enter/Paste Sinhala Transcript Log:\n> ")
        
        # Check termination condition safely
        if user_input.strip().lower() in ['exit', 'quit']:
            print("\nExiting Classifier Session. Goodbye!")
            break
            
        if not user_input.strip():
            print("[Warning] Empty input received. Please enter text.")
            continue
            
        # Execute prediction pipeline
        result = classifier.predict(user_input)
        
        # Display clean structured results down to terminal interface
        print(f"\nPrediction Outcome   : {result['predicted_category']}")
        print(f"Scoring Weights Matrix: {result['raw_scoring_matrix']}")
        print("Matched Evidence Logs :")
        if not result['evidence']:
            print("  No meaningful token alignments mapped above 0.80 threshold.")
        else:
            for log in result['evidence'][:15]:  # Displaying top 15 matches for readability
                print(log)
            if len(result['evidence']) > 15:
                print(f"  ... and {len(result['evidence']) - 15} more logs matched.")