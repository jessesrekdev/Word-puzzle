package com.jessedev.wordconnectx;

import android.app.*;
import android.os.*;
import android.content.*;
import android.content.res.Configuration;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.media.*;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.*;
import java.util.zip.GZIPInputStream;
import java.text.SimpleDateFormat;

public class MainActivity extends Activity {
    static final int INK=0xfff9f4ff, MUTED=0xffb8a9d9, GOLD=0xffffd67c, VIOLET=0xff9d79ff, TEAL=0xff70ead0;
    android.content.SharedPreferences prefs;
    LinearLayout root, boardPane, wheelPane;
    TextView coinsText, status, selectedText, progressText, bonusButton;
    Grid grid; Wheel wheel;
    Level level;
    int total=0, current=1, coins=100;
    Set<String> found=new HashSet<>(), bonus=new HashSet<>(), hints=new HashSet<>();
    Set<String> dictionary=Collections.emptySet();
    boolean dictionaryReady=false, musicOn=false, soundOn=true, playing=false, daily=false, loading=false;
    MediaPlayer music;
    SoundPool sounds; final Map<String,Integer> audio=new HashMap<>();
    String letters="";
    int loadToken=0;
    final Random random=new Random();
    static class Word {
        String text; int r,c; boolean horizontal;
        Word(String[] a){text=a[0];r=Integer.parseInt(a[1]);c=Integer.parseInt(a[2]);horizontal=a[3].equals("H");}
        String key(int i){return (r+(horizontal?0:i))+":"+(c+(horizontal?i:0));}
    }
    static class Level {
        int id,rows,cols; String letters; List<Word> words=new ArrayList<>();
        Level(String line){String[] a=line.split("\\|");id=Integer.parseInt(a[0]);letters=a[1];rows=Integer.parseInt(a[2]);cols=Integer.parseInt(a[3]);for(String s:a[4].split(",")) words.add(new Word(s.split(":")));}
    }
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        prefs=getSharedPreferences("word_connect",MODE_PRIVATE);
        coins=prefs.getInt("coins",100);musicOn=prefs.getBoolean("music",false);soundOn=prefs.getBoolean("sound",true);
        getWindow().setStatusBarColor(0xff181032);getWindow().setNavigationBarColor(0xff181032);
        sounds=new SoundPool.Builder().setMaxStreams(5).setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).build()).build();
        for(String n:new String[]{"btn","word_ok","word_bad","bonus","win","coin","tile_place","select_0","select_1","select_2","select_3","select_4","select_5","select_6","select_7"}){
            int id=getResources().getIdentifier("sfx_"+n,"raw",getPackageName());if(id!=0) audio.put(n,sounds.load(this,id,1));
        }
        try(DataInputStream in=new DataInputStream(getAssets().open("levels.wcx"))){if(in.readInt()!=0x5743584c)throw new IOException("Invalid level header");total=in.readInt();}catch(Exception e){total=0;}
        home();
        new Thread(()->{Set<String> words=new HashSet<>();try(BufferedReader br=new BufferedReader(new InputStreamReader(new GZIPInputStream(getAssets().open("dictionary.wcx")),java.nio.charset.StandardCharsets.UTF_8))){String s;while((s=br.readLine())!=null)words.add(s.split("\\t",2)[0]);runOnUiThread(()->{dictionary=words;dictionaryReady=true;});}catch(Exception ignored){} }).start();
        if(state!=null&&state.getBoolean("playing"))openLevel(state.getInt("level",1),state.getBoolean("daily"));
    }
    @Override protected void onSaveInstanceState(Bundle b){super.onSaveInstanceState(b);b.putBoolean("playing",playing);b.putInt("level",current);b.putBoolean("daily",daily);}
    @Override protected void onResume(){super.onResume();syncMusic();}
    @Override protected void onPause(){super.onPause();if(music!=null&&music.isPlaying())music.pause();if(playing&&level!=null)save();}
    @Override protected void onDestroy(){loadToken++;if(music!=null)music.release();if(sounds!=null)sounds.release();super.onDestroy();}
    void syncMusic(){if(musicOn){if(music==null){music=MediaPlayer.create(this,R.raw.music_fantasy);if(music!=null){music.setLooping(true);music.setVolume(.32f,.32f);}}if(music!=null&&!music.isPlaying())music.start();}else if(music!=null&&music.isPlaying())music.pause();}
    void sfx(String n){Integer id=audio.get(n);if(soundOn&&id!=null&&sounds!=null)sounds.play(id,.65f,.65f,1,0,1);}
    int dp(float x){return Math.round(x*getResources().getDisplayMetrics().density);}
    GradientDrawable bg(int a,int b,float radius){GradientDrawable g=new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{a,b});g.setCornerRadius(dp(radius));return g;}
    TextView label(String s,int size,int color){TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);t.setGravity(Gravity.CENTER);t.setFontFeatureSettings("kern");return t;}
    TextView bold(String s,int size,int color){TextView t=label(s,size,color);t.setTypeface(Typeface.create("sans-serif-medium",Typeface.BOLD));return t;}
    LinearLayout column(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);l.setGravity(Gravity.CENTER_HORIZONTAL);return l;}
    LinearLayout row(){LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.HORIZONTAL);l.setGravity(Gravity.CENTER);return l;}
    void add(LinearLayout p,View v,int h){LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,h<0?h:dp(h));lp.setMargins(0,dp(5),0,dp(5));p.addView(v,lp);}
    void space(LinearLayout p,int h){p.addView(new View(this),new LinearLayout.LayoutParams(1,dp(h)));}
    void shareRow(LinearLayout r,View v){LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(0,dp(56),1);p.setMargins(dp(4),0,dp(4),0);r.addView(v,p);}
    TextView button(String s,boolean primary,Runnable action){TextView t=bold(s,17,primary?0xff26163f:INK);t.setPadding(dp(8),dp(9),dp(8),dp(9));t.setBackground(primary?bg(0xffffe3a1,0xfff1ad57,19):bg(0xff59428e,0xff34245d,17));t.setElevation(dp(4));t.setClickable(true);t.setFocusable(true);t.setOnClickListener(v->{sfx("btn");action.run();});return t;}
    ImageView image(int res,int size){ImageView i=new ImageView(this);i.setImageResource(res);i.setScaleType(ImageView.ScaleType.FIT_CENTER);i.setLayoutParams(new LinearLayout.LayoutParams(dp(size),dp(size)));return i;}
    void shell(){root=column();root.setPadding(dp(18),dp(12),dp(18),dp(18));root.setBackground(bg(0xff171030,0xff38216b,0));ScrollView scroll=new ScrollView(this);scroll.setFillViewport(true);scroll.setClipToPadding(false);scroll.addView(root,new ScrollView.LayoutParams(-1,-2));
        android.widget.FrameLayout frame=new android.widget.FrameLayout(this);frame.setBackgroundColor(0xff171030);frame.addView(scroll,new android.widget.FrameLayout.LayoutParams(-1,-1));setContentView(frame);
        frame.setOnApplyWindowInsetsListener((v,in)->{if(android.os.Build.VERSION.SDK_INT>=30){android.graphics.Insets x=in.getInsets(android.view.WindowInsets.Type.systemBars());v.setPadding(x.left,x.top,x.right,x.bottom);}return in;});}
    int unlocked(){return Math.max(1,Math.min(Math.max(total,1),prefs.getInt("unlocked",1)));}
    void header(String title,Runnable back){LinearLayout r=row();TextView b=button("‹",false,back);r.addView(b,new LinearLayout.LayoutParams(dp(48),dp(48)));TextView titleView=bold(title,21,INK);r.addView(titleView,new LinearLayout.LayoutParams(0,dp(48),1));coinsText=bold("◈ "+coins,17,GOLD);r.addView(coinsText,new LinearLayout.LayoutParams(dp(92),dp(48)));add(root,r,54);}
    void home(){loadToken++;loading=false;if(playing&&level!=null)save();playing=false;daily=false;shell();
        LinearLayout top=row();TextView tag=bold("WORD CONNECT X",14,MUTED);top.addView(tag,new LinearLayout.LayoutParams(0,dp(44),1));coinsText=bold("◈ "+coins,18,GOLD);top.addView(coinsText,new LinearLayout.LayoutParams(dp(90),dp(44)));add(root,top,48);
        space(root,18);root.addView(image(R.drawable.ic_crystal_burst_3d,112));add(root,bold("WORD",47,INK),56);add(root,bold("CONNECT X",38,GOLD),48);add(root,label("A little magic in every word.",16,MUTED),42);
        LinearLayout panel=column();panel.setPadding(dp(16),dp(16),dp(16),dp(16));panel.setBackground(bg(0xff493277,0xff28204c,26));add(panel,label("WORLD "+((unlocked()-1)/100+1)+"  •  YOUR JOURNEY",13,MUTED),28);add(panel,bold("Level "+unlocked(),30,INK),48);
        add(panel,button("▶  PLAY",true,()->openLevel(unlocked(),false)),64);add(root,panel,-2);
        LinearLayout r=row();shareRow(r,button("Levels",false,this::levels));shareRow(r,button("Daily",false,this::dailyGame));add(root,r,60);
        LinearLayout r2=row();shareRow(r2,button("Achievements",false,this::achievements));shareRow(r2,button("Settings",false,this::settings));add(root,r2,60);
        add(root,label(total>0?String.format(java.util.Locale.US,"%,d puzzles • Offline play",total):"Level data could not be loaded",13,MUTED),42);}
    Level readLevel(int id)throws IOException{
        try(DataInputStream in=new DataInputStream(new BufferedInputStream(getAssets().open("levels.wcx")))){
            if(in.readInt()!=0x5743584c)throw new IOException("Invalid level asset");int count=in.readInt(),blocks=in.readInt(),index=(id-1)/100;
            if(id<1||id>count||index>=blocks||blocks>10000)throw new IOException("Level unavailable");int offset=0,length=0;
            for(int i=0;i<blocks;i++){int o=in.readInt(),n=in.readInt();if(i==index){offset=o;length=n;}}
            int remaining=offset-(12+8*blocks);if(remaining<0||length<=0||length>1000000)throw new IOException("Corrupt level block");
            while(remaining>0){int n=in.skipBytes(remaining);if(n<=0){if(in.read()==-1)throw new EOFException();n=1;}remaining-=n;}
            byte[] bytes=new byte[length];in.readFully(bytes);
            try(BufferedReader br=new BufferedReader(new InputStreamReader(new GZIPInputStream(new ByteArrayInputStream(bytes)),java.nio.charset.StandardCharsets.UTF_8))){String line;while((line=br.readLine())!=null)if(line.startsWith(id+"|"))return new Level(line);}
            throw new IOException("Missing level");
        }
    }
    String day(){return new SimpleDateFormat("yyyy-MM-dd",Locale.US).format(new Date());}
    String key(){return daily?"daily_"+day()+"_"+current:"level_"+current;}
    void openLevel(int id,boolean isDaily){
        if(loading)return;
        if(total<1){new AlertDialog.Builder(this).setMessage("The level asset is missing or unreadable.").setPositiveButton("OK",null).show();return;}
        if(playing&&level!=null)save();playing=false;loading=true;final int token=++loadToken;
        shell();header("Loading puzzle",this::home);add(root,label("Preparing the letter wheel…",19,MUTED),120);
        new Thread(()->{try{Level loaded=readLevel(id);runOnUiThread(()->{if(token!=loadToken||isFinishing())return;loading=false;level=loaded;current=id;daily=isDaily;playing=true;
            found=new HashSet<>(prefs.getStringSet(key()+"_found",Collections.emptySet()));bonus=new HashSet<>(prefs.getStringSet(key()+"_bonus",Collections.emptySet()));hints=new HashSet<>(prefs.getStringSet(key()+"_hints",Collections.emptySet()));letters=prefs.getString(key()+"_letters",level.letters);game();if(found.size()==level.words.size()&&!prefs.getBoolean(key()+"_reward",false))win();});
        }catch(Exception e){runOnUiThread(()->{if(token!=loadToken||isFinishing())return;loading=false;home();new AlertDialog.Builder(this).setMessage("Could not read this puzzle.").setPositiveButton("OK",null).show();});}}).start();
    }
    void save(){if(level==null)return;prefs.edit().putInt("coins",coins).putStringSet(key()+"_found",new HashSet<>(found)).putStringSet(key()+"_bonus",new HashSet<>(bonus)).putStringSet(key()+"_hints",new HashSet<>(hints)).putString(key()+"_letters",letters).apply();}
    void game(){shell();header(daily?"Daily challenge":"Level "+current,this::pause);
        progressText=label("",15,MUTED);progressText.setOnClickListener(v->wordBook());add(root,progressText,30);
        boolean wide=getResources().getConfiguration().orientation==Configuration.ORIENTATION_LANDSCAPE;
        LinearLayout play=wide?row():column();play.setGravity(Gravity.CENTER);
        boardPane=column();wheelPane=column();
        if(wide){play.addView(boardPane,new LinearLayout.LayoutParams(0,-2,1));play.addView(wheelPane,new LinearLayout.LayoutParams(0,-2,1));}else{add(play,boardPane,-2);add(play,wheelPane,-2);}
        grid=new Grid();add(boardPane,grid,wide?260:250);
        status=label("Swipe letters to discover words",14,MUTED);add(boardPane,status,38);
        selectedText=bold("CONNECT LETTERS",19,GOLD);add(wheelPane,selectedText,37);
        wheel=new Wheel();wheelPane.addView(wheel,new LinearLayout.LayoutParams(-1,dp(wide?242:286)));
        LinearLayout r=row();shareRow(r,button("Shuffle",false,this::shuffle));shareRow(r,button("Hint ◈ 15",true,this::hint));add(wheelPane,r,60);
        LinearLayout r2=row();bonusButton=button("Bonus "+bonus.size(),false,this::bonusDialog);shareRow(r2,bonusButton);shareRow(r2,button("Pause",false,this::pause));add(wheelPane,r2,60);
        add(root,play,-2);refresh();
        if(found.size()==level.words.size())status.setText("Puzzle completed • use Next to continue");
        if(found.size()==level.words.size())add(root,button(daily||current==total?"Home":"Next level",true,this::next),56);
    }
    void refresh(){if(coinsText!=null)coinsText.setText("◈ "+coins);if(progressText!=null)progressText.setText(found.size()+" / "+level.words.size()+" WORDS  •  "+Math.round(100f*found.size()/level.words.size())+"%");if(bonusButton!=null)bonusButton.setText("Bonus "+bonus.size());if(grid!=null)grid.invalidate();if(wheel!=null)wheel.invalidate();}
    Map<String,Character> cells(){Map<String,Character> m=new LinkedHashMap<>();for(Word w:level.words)for(int i=0;i<w.text.length();i++)m.put(w.key(i),w.text.charAt(i));return m;}
    Set<String> revealed(){Set<String> s=new HashSet<>(hints);for(Word w:level.words)if(found.contains(w.text))for(int i=0;i<w.text.length();i++)s.add(w.key(i));return s;}
    void submit(String word){
        if(!playing)return;if(word.length()<3){if(!word.isEmpty())status.setText("Connect at least 3 letters");return;}
        if(found.size()==level.words.size()){status.setText("Puzzle already completed");return;}
        if(found.contains(word)||bonus.contains(word)){status.setText("Already discovered!");sfx("word_bad");return;}
        for(Word w:level.words)if(w.text.equals(word)){found.add(word);status.setText("Wonderful!  "+word);sfx("word_ok");save();refresh();grid.pop(word);
            if(found.size()==level.words.size())win();return;}
        if(dictionary.contains(word)){bonus.add(word);coins+=2;status.setText("Bonus word! +2 coins");sfx("bonus");save();refresh();return;}
        status.setText(dictionaryReady?"Not a word in this puzzle":"Dictionary still loading; try again");sfx("word_bad");
    }
    void shuffle(){List<Character> a=new ArrayList<>();for(char c:letters.toCharArray())a.add(c);Collections.shuffle(a,random);StringBuilder s=new StringBuilder();for(char c:a)s.append(c);letters=s.toString();wheel.clear();save();refresh();wheel.animate().cancel();wheel.setRotation(-12);wheel.animate().rotation(0).setDuration(260).start();}
    void hint(){if(found.size()==level.words.size())return;if(coins<15){status.setText("You need 15 coins for a hint");return;}Set<String> shown=revealed();for(String k:cells().keySet())if(!shown.contains(k)){hints.add(k);coins-=15;sfx("tile_place");status.setText("A letter has been revealed");save();refresh();return;}status.setText("All letters revealed — connect the words!");}
    void wordBook(){if(found.isEmpty()){status.setText("Discover a word to unlock its definition");return;}List<String> words=new ArrayList<>(found);Collections.sort(words);new AlertDialog.Builder(this).setTitle("Discovered words").setItems(words.toArray(new String[0]),(d,i)->{String word=words.get(i);new Thread(()->{String definition=definition(word);runOnUiThread(()->{if(!isFinishing())new AlertDialog.Builder(this).setTitle(word).setMessage(definition).setPositiveButton("Close",null).show();});}).start();}).setPositiveButton("Close",null).show();}
    String definition(String word){try(DataInputStream in=new DataInputStream(new BufferedInputStream(getAssets().open("definitions.wcx")))){if(in.readInt()!=0x57435844)return "Definition unavailable";int index=word.charAt(0)-'A',offset=0,length=0;for(int i=0;i<26;i++){int a=in.readInt(),b=in.readInt();if(i==index){offset=a;length=b;}}int remaining=offset-212;if(remaining<0||length<=0||length>10000000)return "Definition unavailable";while(remaining>0){int n=in.skipBytes(remaining);if(n<=0){if(in.read()==-1)throw new EOFException();n=1;}remaining-=n;}byte[] data=new byte[length];in.readFully(data);try(BufferedReader br=new BufferedReader(new InputStreamReader(new GZIPInputStream(new ByteArrayInputStream(data)),java.nio.charset.StandardCharsets.UTF_8))){String line;while((line=br.readLine())!=null)if(line.startsWith(word+"\t"))return line.substring(word.length()+1);}}catch(Exception ignored){}return "Definition unavailable";}
    void bonusDialog(){List<String> sorted=new ArrayList<>(bonus);Collections.sort(sorted);new AlertDialog.Builder(this).setTitle("Bonus words • "+bonus.size()).setMessage(sorted.isEmpty()?"Find dictionary words outside the crossword to earn 2 coins.":android.text.TextUtils.join("  •  ",sorted)).setPositiveButton("Close",null).show();}
    void win(){boolean first=!prefs.getBoolean(key()+"_reward",false);int reward=first?(daily?50:25):0;if(first){coins+=reward;android.content.SharedPreferences.Editor e=prefs.edit().putBoolean(key()+"_reward",true);if(!daily)e.putInt("unlocked",Math.min(total,Math.max(unlocked(),current+1)));else e.putInt("daily_wins",prefs.getInt("daily_wins",0)+1);e.apply();}save();refresh();sfx("win");
        new AlertDialog.Builder(this).setTitle("✦  Level complete!").setMessage("Every word discovered.\n"+(reward>0?"+"+reward+" coins earned":"Already rewarded")+"\nKeep your word adventure going!").setCancelable(false).setPositiveButton(daily||current==total?"Home":"Next level",(d,w)->next()).setNegativeButton("Home",(d,w)->home()).show();}
    void next(){if(daily||current==total)home();else openLevel(current+1,false);}
    void pause(){if(!playing){home();return;}new AlertDialog.Builder(this).setTitle("Game paused").setItems(new String[]{"Resume","Restart puzzle","Settings","Home"},(d,i)->{if(i==1){new AlertDialog.Builder(this).setMessage("Clear the letters revealed and restart? Coins already spent or earned will not change.").setNegativeButton("Cancel",null).setPositiveButton("Restart",(dd,ii)->{found.clear();hints.clear();letters=level.letters;save();game();}).show();}else if(i==2)settingsDialog();else if(i==3)home();}).show();}
    void dailyGame(){if(total==0){openLevel(1,true);return;}long days=System.currentTimeMillis()/86400000L;int id=1+(int)((days%total+total)%total);openLevel(id,true);}
    void levels(){shell();header("Level map",this::home);int page=(unlocked()-1)/30;showLevels(page);}
    void showLevels(int page){shell();header("Level map",this::home);add(root,bold("World "+(page*30/100+1),28,GOLD),58);add(root,label("Complete each puzzle to unlock the next",14,MUTED),38);
        for(int i=0;i<6;i++){LinearLayout r=row();for(int j=0;j<5;j++){int id=page*30+i*5+j+1;if(id>total)break;boolean open=id<=unlocked();boolean done=prefs.getBoolean("level_"+id+"_reward",false);TextView b=button((done?"✓ ":open?"":"🔒 ")+id,open,()->openLevel(id,false));if(!open){b.setEnabled(false);b.setAlpha(.4f);}LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,dp(58),1);lp.setMargins(dp(3),dp(3),dp(3),dp(3));r.addView(b,lp);}add(root,r,64);}
        LinearLayout nav=row();TextView prev=button("Previous",false,()->showLevels(page-1));prev.setEnabled(page>0);prev.setAlpha(page>0?1:.4f);shareRow(nav,prev);TextView next=button("Next",false,()->showLevels(page+1));next.setEnabled((page+1)*30<total);next.setAlpha(next.isEnabled()?1:.4f);shareRow(nav,next);add(root,nav,60);}
    void achievements(){shell();header("Achievements",this::home);int completed=unlocked()-1+(total>0&&prefs.getBoolean("level_"+total+"_reward",false)?1:0);add(root,bold("Your collection",30,GOLD),65);String[] names={"First discovery","Word explorer","Puzzle master","Century club","Daily adventurer"};int[] goals={1,10,50,100,1};for(int i=0;i<names.length;i++){int count=i==4?prefs.getInt("daily_wins",0):completed;add(root,button((count>=goals[i]?"★  ":"☆  ")+names[i]+"  •  "+Math.min(count,goals[i])+"/"+goals[i],count>=goals[i],()->{}),64);} }
    void settings(){shell();header("Settings",this::home);add(root,bold("Make it yours",28,GOLD),64);add(root,button("Music: "+(musicOn?"On":"Off"),false,()->{musicOn=!musicOn;prefs.edit().putBoolean("music",musicOn).apply();syncMusic();settings();}),64);add(root,button("Sound: "+(soundOn?"On":"Off"),false,()->{soundOn=!soundOn;prefs.edit().putBoolean("sound",soundOn).apply();settings();}),64);add(root,label("Word Connect X • 1.0 • Offline puzzle game",14,MUTED),64);}
    void settingsDialog(){String[] items={"Background music","Sound effects"};boolean[] values={musicOn,soundOn};new AlertDialog.Builder(this).setTitle("Settings").setMultiChoiceItems(items,values,(d,i,on)->{if(i==0){musicOn=on;syncMusic();}else soundOn=on;prefs.edit().putBoolean("music",musicOn).putBoolean("sound",soundOn).apply();}).setPositiveButton("Done",null).show();}
    @Override public void onBackPressed(){if(playing)pause();else home();}
    class Grid extends View{
        Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);String popping="";float pulse=0;android.animation.ValueAnimator animation;void pop(String word){if(animation!=null)animation.cancel();popping=word;animation=android.animation.ValueAnimator.ofFloat(0,1);animation.setDuration(430);animation.addUpdateListener(a->{pulse=(float)a.getAnimatedValue();invalidate();});animation.start();}Grid(){super(MainActivity.this);setContentDescription("Crossword grid");}
        @Override protected void onDraw(Canvas c){super.onDraw(c);float size=Math.min(Math.min((getWidth()-dp(16))/(float)level.cols,(getHeight()-dp(12))/(float)level.rows),dp(62));float left=(getWidth()-size*level.cols)/2,top=(getHeight()-size*level.rows)/2;Set<String> shown=revealed();
            for(Map.Entry<String,Character> e:cells().entrySet()){String[] a=e.getKey().split(":");float x=left+Integer.parseInt(a[1])*size,y=top+Integer.parseInt(a[0])*size,gap=Math.max(2,size*.065f);RectF r=new RectF(x+gap,y+gap,x+size-gap,y+size-gap);boolean yes=shown.contains(e.getKey());float rad=size*.18f;boolean animating=false;for(Word w:level.words)if(w.text.equals(popping))for(int i=0;i<w.text.length();i++)if(w.key(i).equals(e.getKey()))animating=true;c.save();if(animating){float scale=1+.14f*(float)Math.sin(Math.PI*pulse);c.scale(scale,scale,r.centerX(),r.centerY());}
                p.setShader(null);p.setColor(0xff181033);c.drawRoundRect(new RectF(r.left,r.top+dp(3),r.right,r.bottom+dp(3)),rad,rad,p);
                p.setShader(new LinearGradient(r.left,r.top,r.right,r.bottom,yes?0xffffe9a8:0xff8064b7,yes?0xffe9a74c:0xff443165,Shader.TileMode.CLAMP));c.drawRoundRect(r,rad,rad,p);p.setShader(null);
                p.setColor(yes?0xff402849:0xffb3a0de);p.setTextAlign(Paint.Align.CENTER);p.setTypeface(Typeface.create("sans-serif",Typeface.BOLD));p.setTextSize(size*.46f);c.drawText(yes?e.getValue().toString():"·",r.centerX(),r.centerY()-(p.ascent()+p.descent())/2,p);c.restore();}
        }
    }
    class Wheel extends View {
        Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);List<Integer> path=new ArrayList<>();float[] xs,ys;float radius,cx,cy, fingerX,fingerY;boolean active;
        Wheel(){super(MainActivity.this);setLayerType(View.LAYER_TYPE_SOFTWARE,null);setContentDescription("Letter wheel. Drag across letters to spell a word.");}
        void geom(){int n=letters.length();cx=getWidth()/2f;cy=getHeight()/2f;float outer=Math.min(getWidth(),getHeight())*.44f;radius=Math.min(dp(32),outer*(n>6?.20f:.27f));float ring=outer-radius;xs=new float[n];ys=new float[n];for(int i=0;i<n;i++){double a=-Math.PI/2+i*2*Math.PI/n;xs[i]=cx+ring*(float)Math.cos(a);ys[i]=cy+ring*(float)Math.sin(a);}}
        @Override protected void onDraw(Canvas c){geom();float outer=Math.min(getWidth(),getHeight())*.46f;p.setShader(new RadialGradient(cx,cy,outer,new int[]{0xff4b397e,0xff211740},null,Shader.TileMode.CLAMP));c.drawCircle(cx,cy,outer,p);p.setShader(null);p.setStyle(Paint.Style.STROKE);p.setStrokeWidth(dp(2));p.setColor(0xff7458a9);c.drawCircle(cx,cy,outer,p);p.setStyle(Paint.Style.FILL);p.setColor(0xff8d72bd);p.setTextSize(dp(25));p.setTextAlign(Paint.Align.CENTER);c.drawText("✧",cx,cy-(p.ascent()+p.descent())/2,p);
            if(!path.isEmpty()){p.setColor(0xffd1b5ff);p.setStrokeWidth(dp(9));p.setStrokeCap(Paint.Cap.ROUND);for(int i=1;i<path.size();i++)c.drawLine(xs[path.get(i-1)],ys[path.get(i-1)],xs[path.get(i)],ys[path.get(i)],p);if(active){int last=path.get(path.size()-1);c.drawLine(xs[last],ys[last],fingerX,fingerY,p);}}
            for(int i=0;i<letters.length();i++){float x=xs[i],y=ys[i];boolean sel=path.contains(i);p.setColor(0xff120d2c);c.drawCircle(x,y+dp(5),radius,p);p.setShader(new LinearGradient(x,y-radius,x,y+radius,sel?0xffffe8ac:0xfff6eaff,sel?0xffecaa50:0xffae91e7,Shader.TileMode.CLAMP));c.drawCircle(x,y,radius,p);p.setShader(null);p.setColor(0xff392451);p.setTypeface(Typeface.create("sans-serif",Typeface.BOLD));p.setTextSize(radius*.94f);p.setTextAlign(Paint.Align.CENTER);c.drawText(String.valueOf(letters.charAt(i)),x,y-(p.ascent()+p.descent())/2,p);}
        }
        String word(){StringBuilder s=new StringBuilder();for(int i:path)s.append(letters.charAt(i));return s.toString();}
        void clear(){active=false;path.clear();if(selectedText!=null)selectedText.setText("CONNECT LETTERS");invalidate();}
        void track(float x,float y){fingerX=x;fingerY=y;int hit=-1;for(int i=0;i<xs.length;i++)if(Math.hypot(x-xs[i],y-ys[i])<=radius*1.14){hit=i;break;}if(hit>=0){int n=path.size();if(n>1&&path.get(n-2)==hit)path.remove(n-1);else if(!path.contains(hit)){path.add(hit);sfx("select_"+Math.min(7,path.size()-1));}}selectedText.setText(path.isEmpty()?"CONNECT LETTERS":word());invalidate();}
        @Override public boolean onTouchEvent(android.view.MotionEvent e){geom();switch(e.getActionMasked()){case MotionEvent.ACTION_DOWN:getParent().requestDisallowInterceptTouchEvent(true);path.clear();active=true;track(e.getX(),e.getY());return true;case MotionEvent.ACTION_MOVE:for(int i=0;i<e.getHistorySize();i++)track(e.getHistoricalX(i),e.getHistoricalY(i));track(e.getX(),e.getY());return true;case MotionEvent.ACTION_UP:track(e.getX(),e.getY());String result=word();clear();getParent().requestDisallowInterceptTouchEvent(false);performClick();submit(result);return true;case MotionEvent.ACTION_CANCEL:clear();getParent().requestDisallowInterceptTouchEvent(false);return true;default:return true;}}
        @Override public boolean performClick(){super.performClick();return true;}
    }
}
