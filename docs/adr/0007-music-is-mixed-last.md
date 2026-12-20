# 7. Background music is mixed last

**Context.** A song can be louder or quieter than a voice, longer or shorter than a video, and cover what is said.

**Choice.** One song per video, mixed by ffmpeg after the shots are joined. Voice and song are measured, and set to
known levels: the voice at -14 LUFS, where YouTube, TikTok and Instagram play things, and the song below it. The voice
turns the song down while it is heard.

**Why.** Measuring makes the volume slider mean the same for any song. Mixed last, a new song or volume takes seconds
and draws nothing again. A video without music is joined as before, with its sound untouched. Music that characters
dance to is still a shot's own audio.
