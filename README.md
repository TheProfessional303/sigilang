================================================================================
                    SIGILANG v0.4 COMPLETE DEVELOPER MANUAL
              Starter Skeletons, Architecture, Examples & Reference
================================================================================

TABLE OF CONTENTS
  1. Quick Start & Running SigiLang
  2. The Golden Rule: Spaced Lexer & Syntax Anatomy
  3. Starter Skeletons (Copy-Paste Templates)
  4. Variables, Collections & Nested Mutations (`V =`)
  5. Scope Rules: Local vs. Global vs. Class (`V = global` / `V = class`)
  6. Control Flow: Conditionals (`I =`) & Loops (`L =`)
  7. Functions, Built-ins & Python Imports (`F =`)
  8. Object-Oriented Programming: Classes & Methods (`C =`)
  9. Error Handling (`T =`) & Live Help (`H =`)
 10. Built-in `game` Module Complete Reference
 11. How Everything Fits Together (3 Complete Programs)
 12. Common Errors & Debugging Checklist

================================================================================
1. QUICK START & RUNNING SIGILANG
================================================================================
- Run Interactive REPL:
    python3 sigilang_transpiler.py
- Run a .sgl Script File:
    python3 sigilang_transpiler.py my_program.sgl
- Optional Terminal Shortcut (`runsgl` on macOS/Linux):
    alias runsgl='python3 /full/path/to/sigilang_transpiler.py'
- Versioning System (Geometry Dash Progression: 0.1 -> 0.9 -> 1.0):
    * Regular Update : +0.1  (e.g., v0.4 -> v0.5)
    * Major Update   : +0.2  (e.g., v0.2 -> v0.4)
    * Bugfix         : +0.01 (temporary; dropped on the next update)

================================================================================
2. THE GOLDEN RULE: SPACED LEXER & SYNTAX ANATOMY
================================================================================
SigiLang splits tokens by whitespace first, then strips outer punctuation.
Because of this, spaces around operators, colons, commas, and inside brackets
are REQUIRED.

  [CORRECT]                               [WRONG - WILL THROW SYNTAX ERROR]
  V = x: ( 5 + 3 ) * 2;                   V = x:(5+3)*2;
  I = ( x >= 10 and y != 0 ) {            I = (x>=10 and y!=0) {
  F = print( "Hi" , name );               F = print("Hi",name);
  V = neg: 5-;                            V = neg: -5;

EXCEPTIONS THAT SPLIT AUTOMATICALLY:
  - Dots (`.`)           : `player.hp`, `g.rect(...)` work without spaces.
  - Index brackets (`[]`): `grid[ 0 ][ 1 ]` works (`[ 0 ]` keeps inner spaces).
  - Function call `(`    : Attach `(` directly to the name: `print( ... )`.
  - Strings (`"..."`)    : Spaces and `//` inside quotes are preserved safely.
  - Comments (`//`)      : Everything after `//` outside quotes is ignored.

================================================================================
3. STARTER SKELETONS (COPY-PASTE TEMPLATES)
================================================================================

--- SKELETON A: Basic Script Template ---
// 1. Setup & Variables
V = app_name: "My SigiLang App";
V = counter: 0;

// 2. Helper Functions
F = make_func greet( user ) {
    F = print( "Hello," , user , "!" );
}

// 3. Main Logic
F = greet( "Developer" );
L = for ( 0 , 3 , + 1 , i ) {
    V = counter: ( + 1 );
    F = print( "Tick:" , counter );
}

--- SKELETON B: Interactive CLI Menu Loop ---
V = running: 1;
L = while ( running == 1 ) {
    V = cmd: F = input( "Enter command (hi / quit): " );
    I = ( cmd == "hi" ) {
        F = print( "Hey there!" );
    } OR ( cmd == "quit" ) {
        V = running: 0;
    } ELSE {
        F = print( "Unknown command:" , cmd );
    }
}

--- SKELETON C: 60-FPS 2D Game Loop ---
F = import game as g;
F = g.window( 640 , 480 , "My SigiLang Game" );

// Game State
V = x: 300;
V = y: 220;

// Main Frame Loop
L = while ( g.is_open() == 1 ) {
    // 1. Input
    I = ( g.key( "LEFT" ) == 1 ) { V = x: ( - 5 ); }
    I = ( g.key( "RIGHT" ) == 1 ) { V = x: ( + 5 ); }

    // 2. Render
    F = g.clear( "black" );
    F = g.rect( x , y , 40 , 40 , "cyan" );
    F = g.update();
}

================================================================================
4. VARIABLES, COLLECTIONS & NESTED MUTATIONS (`V =`)
================================================================================
// Primitives
V = count: 10;                  // Integer
V = ratio: 3.14;                // Float
V = offset: 25-;                // Negative number (-25)
V = title: "SigiLang\nv0.4";    // String (supports \n, \t, \", \\)
V = is_ready: 1;                // Boolean (1 = true, 0 = false)

// Collections
V = empty_list: ( );
V = single_list: ( 42 , );      // Trailing comma distinguishes 1-item list
V = nums: ( 10 , 20 , 30 );     // Multi-item list
V = unique_tags: [ "a" , "b" ]; // Set (unique elements)
V = stats: { "hp": 100 , "mp": 50 }; // Dictionary

// Reading & Writing Nested Data
V = matrix: ( ( 1 , 2 ) , ( 3 , 4 ) );
F = print( matrix[ 1 ][ 0 ] );  // Prints 3
V = matrix[ 1 ][ 0 ]: 99;       // Updates element in place
V = stats[ "hp" ]: 85;          // Updates dictionary key

// In-Place Mutations: V = target: ( OP value );
V = count: ( + 5 );             // count = count + 5  (15)
V = count: ( - 3 );             // count = count - 3  (12)
V = count: ( * 2 );             // count = count * 2  (24)
V = count: ( / 4 );             // count = count / 4  (6.0)
V = count: ( % 4 );             // count = count % 4  (2.0)
V = count: ( ** 3 );            // count = count ** 3 (8.0)
V = nums: ( + 40 );             // Appends 40 to list `nums`
V = unique_tags: ( + "c" );     // Adds "c" to set
V = unique_tags: ( - "a" );     // Removes "a" from set

================================================================================
5. SCOPE RULES: LOCAL VS. GLOBAL VS. CLASS
================================================================================
How variables resolve inside functions and class methods:
- By default, writing `V = x: 10;` inside a function or method creates a LOCAL
  variable `x` that disappears when the function finishes.
- To modify a GLOBAL variable inside a function, link it first with `V = global`.
- To read or modify an OBJECT'S property inside a class method, link it first
  with `V = class`.

// Global Link Example
V = high_score: 0;

F = make_func update_high_score( new_score ) {
    V = global high_score;
    I = ( new_score > high_score ) {
        V = high_score: new_score;
    }
}

// Aliasing a Global or Class Variable (avoids name collisions)
F = make_func reset_with_alias() {
    V = global high_score as hs;
    V = hs: 0;
}

================================================================================
6. CONTROL FLOW: CONDITIONALS (`I =`) & LOOPS (`L =`)
================================================================================
// Conditionals: I = ( cond ) { ... } OR ( cond ) { ... } ELSE { ... }
// Operator Precedence: **  ->  * / %  ->  + -  ->  == != < > <= >=  ->  not  ->  and  ->  or
I = ( hp > 0 and not ( poisoned == 1 ) ) {
    F = print( "Healthy!" );
} OR ( hp > 0 ) {
    F = print( "Poisoned!" );
} ELSE {
    F = print( "Game Over." );
}

// For Loop: L = for ( start , end , step_op step_val , var ) { ... }
// - Uses `var < end` when step_op is `+` or `*`
// - Uses `var > end` when step_op is `-` or `/`
L = for ( 0 , 10 , + 2 , n ) {
    F = print( n );             // Prints 0, 2, 4, 6, 8
}

L = for ( 10 , 0 , - 3 , n ) {
    F = print( n );             // Prints 10, 7, 4, 1
}

// While Loop & Break
V = tries: 0;
L = while ( tries < 100 ) {
    V = tries: ( + 1 );
    I = ( tries == 5 ) {
        break;                  // Exits loop immediately
    }
}

// Forever Loop
L = forever {
    V = ans: F = input( "Type 'stop' to exit: " );
    I = ( ans == "stop" ) {
        break;
    }
}

================================================================================
7. FUNCTIONS, BUILT-INS & PYTHON IMPORTS (`F =`)
================================================================================
// Defining Functions (type labels like `number:` or `text:` are optional docs)
F = make_func calc_area( number:w , number:h ) {
    return w * h;
}

// Calling Functions
// Inside expressions, both `calc_area( 4 , 5 )` and `F = calc_area( 4 , 5 )` work!
V = area: calc_area( 4 , 5 );
F = print( "Area is:" , F = calc_area( 4 , 5 ) );

// Deleting Functions
F = del_func calc_area;

// Built-in Functions Available Anywhere (via Python builtins):
//   print( a , b , ... )   -> Prints values separated by spaces
//   input( prompt )        -> Reads string input from terminal
//   len( collection )      -> Returns length of list, dict, set, or string
//   int( val ) / float( val ) / str( val ) -> Type conversions
//   abs( n ) / round( n ) / min( a , b ) / max( a , b )
//   exec( python_code )    -> Executes raw Python code string

// Importing Python Standard Library Modules
F = import math as m;
F = import random as rand;
F = print( "Square root:" , m.sqrt( 81 ) );
F = print( "Random 1-10:" , rand.randint( 1 , 10 ) );

================================================================================
8. OBJECT-ORIENTED PROGRAMMING: CLASSES & METHODS (`C =`)
================================================================================
How Classes Work Together:
1. Top-level `V = prop: val;` statements inside `C = make_class` become the
   instance's initial properties.
2. Top-level `F = make_func method(...)` statements become the instance's methods.
3. Instantiate objects using `new ClassName( args )`.
4. Inside any method, use `V = class prop_name;` to read or mutate that specific
   instance's property.

C = make_class Enemy( kind , start_hp , dmg ) {
    V = name: kind;
    V = hp: start_hp;
    V = damage: dmg;

    F = make_func hit( amount ) {
        V = class hp;
        V = hp: ( - amount );
        I = ( hp < 0 ) {
            V = hp: 0;
        }
        return hp;
    }

    F = make_func is_alive() {
        V = class hp;
        I = ( hp > 0 ) {
            return 1;
        }
        return 0;
    }
}

V = slime: new Enemy( "Green Slime" , 30 , 5 );
F = print( slime.name , "HP:" , slime.hp );
F = slime.hit( 12 );
F = print( "After hit HP:" , slime.hp , "Alive:" , slime.is_alive() );

// Remove a class blueprint
C = del_class Enemy;

================================================================================
9. ERROR HANDLING (`T =`) & LIVE HELP (`H =`)
================================================================================
// Catching Runtime Errors (division by zero, missing keys, bad types, etc.)
T = {
    V = list: ( 1 , 2 );
    V = bad: list[ 99 ];
} CATCH ( err ) {
    F = print( "Recovered from error ->" , err );
}

// Inspecting Signatures with H =
H = Enemy;          // Prints constructor parameter count and names
H = calc_area;      // Prints function parameter count and names
H = g.circle;       // Prints built-in game method parameters

================================================================================
10. BUILT-IN `game` MODULE COMPLETE REFERENCE
================================================================================
Import with: `F = import game as g;`

  g.window( width , height , title )
    Creates the game window and canvas. Must be called before drawing.

  g.clear( color )
    Clears the entire canvas and sets background color (e.g., "black", "#111827").

  g.rect( x , y , width , height , color )
    Draws a filled rectangle with top-left corner at (x, y).

  g.circle( x , y , radius , color )
    Draws a filled circle centered at (x, y) with given radius.

  g.text( x , y , message , color )
    Draws bold Courier text centered at (x, y).

  g.key( key_name )
    Returns 1 if key is currently held down, 0 otherwise.
    Common key names: "LEFT", "RIGHT", "UP", "DOWN", "SPACE", "RETURN", "W", "A", "S", "D"

  g.mouse_x() / g.mouse_y()
    Returns current cursor X or Y pixel coordinate inside the window.

  g.mouse_down()
    Returns 1 while left mouse button is pressed, 0 otherwise.

  g.is_open()
    Returns 1 while the window is still open; becomes 0 when user closes it.

  g.update()
    Renders the current frame and paces the loop at ~60 FPS.

================================================================================
11. HOW EVERYTHING FITS TOGETHER (3 COMPLETE PROGRAMS)
================================================================================

--- EXAMPLE 1: Number Guessing Game (Loops + Conditionals + Random + Try) ---
F = import random as r;
V = secret: r.randint( 1 , 20 );
V = attempts: 0;

F = print( "Guess the secret number between 1 and 20!" );

L = forever {
    T = {
        V = raw: F = input( "Your guess: " );
        V = guess: int( raw );
        V = attempts: ( + 1 );

        I = ( guess == secret ) {
            F = print( "You got it in" , attempts , "tries!" );
            break;
        } OR ( guess < secret ) {
            F = print( "Too low!" );
        } ELSE {
            F = print( "Too high!" );
        }
    } CATCH ( err ) {
        F = print( "Please enter a valid number!" );
    }
}

--- EXAMPLE 2: RPG Battle System (Classes + Lists + Methods) ---
C = make_class Fighter( name , hp , atk ) {
    V = name: name;
    V = hp: hp;
    V = atk: atk;

    F = make_func attack( target ) {
        V = class atk;
        V = class name;
        V = target.hp: ( - atk );
        F = print( name , "hits" , target.name , "for" , atk , "damage!" );
    }
}

V = hero: new Fighter( "Sigi" , 100 , 22 );
V = boss: new Fighter( "NullPointer" , 80 , 15 );

L = while ( hero.hp > 0 and boss.hp > 0 ) {
    F = hero.attack( boss );
    I = ( boss.hp > 0 ) {
        F = boss.attack( hero );
    }
    F = print( "Status ->" , hero.name , ":" , hero.hp , "|" , boss.name , ":" , boss.hp );
}

--- EXAMPLE 3: Mini Geometry Dash Cube Jumper (`gd_mini.sgl`) ---
F = import game as g;
F = import random as r;

F = g.window( 600 , 300 , "SigiDash v0.4" );

V = py: 210;
V = vy: 0;
V = on_ground: 1;
V = spike_x: 600;
V = score: 0;
V = dead: 0;

L = while ( g.is_open() == 1 ) {
    I = ( dead == 0 ) {
        // Jump with SPACE or Mouse Click
        I = ( ( g.key( "SPACE" ) == 1 or g.mouse_down() == 1 ) and on_ground == 1 ) {
            V = vy: 14-;
            V = on_ground: 0;
        }

        // Gravity & Floor Collision
        V = py: ( + vy );
        V = vy: ( + 1 );
        I = ( py >= 210 ) {
            V = py: 210;
            V = vy: 0;
            V = on_ground: 1;
        }

        // Move Obstacle
        V = spike_x: ( - 8 );
        I = ( spike_x < 30- ) {
            V = spike_x: 600 + r.randint( 0 , 120 );
            V = score: ( + 1 );
        }

        // Hitbox Check (Player at x=80..110, y=py..py+30; Spike at spike_x..spike_x+25, y=215..240)
        I = ( spike_x < 110 and spike_x + 25 > 80 and py + 30 > 215 ) {
            V = dead: 1;
        }
    } ELSE {
        // Restart on R key
        I = ( g.key( "R" ) == 1 ) {
            V = py: 210;
            V = vy: 0;
            V = spike_x: 600;
            V = score: 0;
            V = dead: 0;
        }
    }

    // Render Frame
    F = g.clear( "#0f172a" );
    F = g.rect( 0 , 240 , 600 , 60 , "#1e293b" );       // Ground
    F = g.rect( 80 , py , 30 , 30 , "#38bdf8" );        // Cube Player
    F = g.rect( spike_x , 215 , 25 , 25 , "#f43f5e" );  // Obstacle
    F = g.text( 300 , 30 , "Score: " + str( score ) , "white" );

    I = ( dead == 1 ) {
        F = g.text( 300 , 130 , "CRASHED! Press R to Restart" , "#fbbf24" );
    }

    F = g.update();
}

================================================================================
12. COMMON ERRORS & DEBUGGING CHECKLIST
================================================================================
1. `Invalid or unspaced token`
   -> You forgot spaces around an operator, colon, or parenthesis.
      Fix: Change `V = x:5+2;` to `V = x: 5 + 2;`.

2. `Expected ';', got ...`
   -> Missing semicolon at the end of a `V =`, `F =`, `H =`, `return`, or `break`.

3. `KeyError` when modifying a variable inside a function or method
   -> You tried to mutate a global or class variable without linking it first.
      Fix: Add `V = global var_name;` (in functions) or `V = class prop_name;`
      (in class methods) at the top of the block.

4. Using `-5` instead of `5-`
   -> Negative number literals in SigiLang put the minus sign AFTER the digits
      (`5-`), or wrap an expression in `-( 5 )`.

5. REPL stuck on `...  ` prompt
   -> An unclosed `{` brace is still open. Type `}` and press Enter, or press
      `Ctrl + C` to reset the prompt.
================================================================================

Thank you for downloading SigiLang.
