AIST1110 Jeopardy Game

This is a Jeopardy-style quiz game made with Python and PyGame.

The game has three players:
- You
- AI No.1
- AI No.2

The game uses a 5 x 6 Jeopardy board. There are 6 categories and 5 point values:
$200, $400, $600, $800, and $1000.(or double)

The game includes:
- Jeopardy round
- Double Jeopardy round
- Final Jeopardy round
- Daily Double clues
- AI opponents
- Power-ups
- Background image
- Background music 
- AI-generated questions using the CUHK Azure OpenAI API

How to Run

1. Install the required packages:

   pip install pygame openai python-dotenv

2. Create a .env file in the same folder as main.py.

   The .env file should contain:

   AZURE_API_KEY=your_key

3. Run the game:

   python main.py

How to Play

Click Start Game to begin.

On the board, choose one question cell by clicking a point value.

If the clue is not a Daily Double, players enter a buzzing stage. You can click the Attempt button to answer. AI players may also buzz in.

If the selected clue is a Daily Double, only the player who picked it can answer. That player can choose a wager before answering.

Each question has three answer choices.

If the answer is correct, the player gains the clue points.
If the answer is wrong, the player loses the clue points.

After a clue is answered, it becomes USED and cannot be selected again.

The player answer the question correctly can pick the next question.

If the other two players choose wrong answers, the third player will get the mark.

In the Double Jeopardy round, point values are doubled.

In Final Jeopardy, the category is shown first. Then the player can choose a wager and answer one final question.

The player with the highest final score wins.

Files

main.py              starts the game
game.py              controls the main game flow
board.py             draws and manages the Jeopardy board
question.py          stores question data
player.py            stores human player, AI players, and power-ups
scoreboard.py        draws player scores
ui.py                contains Button and TextBox classes
ai_generator.py      calls the Azure OpenAI API and creates questions

Resource Acknowledgement

Background image:
Blue neon glowing star background from Freepik.
Source: https://www.magnific.com/vectors/blue-game-show-background
File used in this project: images/background.png
Used only for this course project.

Background music:
"Jeopardy Theme Song" by alexander, Orange Free Sounds, October 7, 2014.
Source: https://orangefreesounds.com/jeopardy-theme-song/
File used in this project: sounds/bgm.mp3
Used only for this course project.

Important Notes

The .env file is not included in the submission because it contains the API key.

If the API does not work, the game can still use local sample questions, so the program can still run for testing.