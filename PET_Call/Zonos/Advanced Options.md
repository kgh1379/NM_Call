
Parameter	Type	Description	Constraints
text	string	The text to convert to speech	Required
speaker_audio	string	Base64-encoded audio file for voice cloning	Optional
seconds	float	Duration of the generated audio	Optional, Min: 1, Max: 30
seed	integer	Random seed for reproducible generation	Optional, Min: -1, Max: 2147483647
speaking_rate	float	Speed of speech	Optional, Min: 5, Max: 35
language_iso_code	string	Language code (e.g., "en-us", "fr-fr")	Optional
mime_type	string	Output audio format (e.g., "audio/webm")	Optional