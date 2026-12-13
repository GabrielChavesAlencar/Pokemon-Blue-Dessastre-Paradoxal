# frozen_string_literal: true
# A 2D adaptation of the USUM Mantine Surf course. Rendering lives in the
# temporary RGSS scene; score/time rules are independent of maps and saves.
module BlueAlolaV01MantineCourse
  DISTANCE=150.0
  LANES=3
  SPEED=7.0
  MAX_TIME=55.0
  OBSTACLES=[
    [24,0],[38,1],[52,2],[70,0],[86,1],[107,2],[126,0],[139,1],
  ].map(&:freeze).freeze
  WAVES=[33,59,82,102,132].freeze
  Result=Struct.new(:completed,:score,:hits,:tricks,:time,keyword_init:true)

  class Run
    attr_reader :distance,:lane,:score,:hits,:tricks,:seconds,:air,:speed,:complete
    def initialize
      @distance=@score=@hits=@tricks=@seconds=@air=0
      @speed=SPEED
      @lane=1
      @lane_delay=0.0
      @hit_index=0
      @tricked=false
      @combo=0
      @complete=false
    end

    def tick(dt,command=0,jump=false)
      raise ArgumentError,"invalid Mantine command" unless [0,2,4,6,8].include?(command)
      raise ArgumentError,"invalid Mantine rate" unless dt.is_a?(Numeric) && dt.finite? && (0..0.15).cover?(dt)
      return if @complete
      @seconds+=dt
      @lane_delay=[@lane_delay-dt,0].max
      if [2,8].include?(command) && @lane_delay.zero?
        @lane=(@lane+(command==2 ? 1 : -1)).clamp(0,LANES-1)
        @lane_delay=0.16
      end
      @air=[@air-dt,0].max
      if jump && @air.zero?
        near_wave=WAVES.any? { |crest| (crest-@distance).abs<=5 }
        @air=near_wave ? 1.1 : 0.35
        @tricked=false
      end
      if @air>0.4 && !@tricked && [4,6].include?(command)
        @combo=[@combo+1,6].min
        @score+=70+25*@combo
        @tricks+=1
        @tricked=true
      end

      target=command==6 && @air.zero? ? 9.0 : command==4 && @air.zero? ? 5.0 : SPEED
      @speed+=(target-@speed)*[dt*4,1].min
      @distance=[@distance+@speed*dt,DISTANCE].min
      while @hit_index<OBSTACLES.length && OBSTACLES[@hit_index][0]<=@distance
        _,lane=OBSTACLES[@hit_index]
        if @lane==lane && @air.zero?
          @score=[0,@score-55].max
          @hits+=1
          @combo=0
          @speed=3.2
        else
          @score+=45
        end
        @hit_index+=1
      end
      @complete=@distance>=DISTANCE
    end

    def result(completed=@complete)
      Result.new(completed:completed && @complete,score:@score,hits:@hits,tricks:@tricks,time:@seconds).freeze
    end
  end

  def self.play
    scene=Run.new
    view=Viewport.new(0,0,Graphics.width,Graphics.height)
    view.z=99_995
    sprite=Sprite.new(view)
    sprite.bitmap=Bitmap.new(Graphics.width,Graphics.height)
    model=PokemonSprite.new(view)
    if GameData::Species.exists?(:MANTINE)
      model.setPokemonBitmap(Pokemon.new(:MANTINE,1))
      model.zoom_x=model.zoom_y=0.38
      model.z=2
    end
    clock=System.uptime
    loop do
      Graphics.update
      Input.update
      return scene.result(false) if Input.trigger?(Input::BACK)
      now=System.uptime
      dt=(now-clock).clamp(0.0,0.15)
      clock=now
      scene.tick(dt,Input.dir4,Input.trigger?(Input::USE))
      draw(sprite.bitmap,scene)
      if model.bitmap
        model.x=Graphics.width/5-(model.bitmap.width*model.zoom_x/2)
        model.y=70+scene.lane*((Graphics.height-144)/3)+(Graphics.height-144)/6-
          (scene.air>0 ? 12 : 0)-(model.bitmap.height*model.zoom_y/2)
      end
      return scene.result if scene.complete
      return scene.result(false) if scene.seconds>MAX_TIME
    end
  ensure
    model&.dispose
    sprite&.bitmap&.dispose
    sprite&.dispose
    view&.dispose
  end

  def self.draw(b,run)
    w,h=b.width,b.height
    b.fill_rect(0,0,w,h,Color.new(19,63,104))
    top=70
    gap=(h-144)/3
    3.times do |i|
      y=top+i*gap
      b.fill_rect(15,y,w-30,gap-3,Color.new(28,114+i*15,168+i*11))
    end
    range=37
    origin=w/5
    WAVES.each do |crest|
      dist=crest-run.distance
      next unless (0..range).cover?(dist)
      x=origin+((w-origin-25)*dist/range).to_i
      b.fill_rect(x,top,5,gap*3-4,Color.new(111,214,231))
    end
    OBSTACLES.each do |position,lane|
      dist=position-run.distance
      next unless (0..range).cover?(dist)
      x=origin+((w-origin-25)*dist/range).to_i
      b.fill_rect(x-7,top+lane*gap+gap/2-6,14,12,Color.new(171,70,74))
    end
    y=top+run.lane*gap+gap/2-(run.air>0 ? 10 : 0)
    b.fill_rect(origin-11,y-6,23,13,Color.new(232,226,169))
    b.draw_text(12,9,w-24,27,"Mantine Surf · Melemele → Akala",0)
    b.draw_text(12,36,w-24,21,"#{(run.distance*100/DISTANCE).to_i}%     #{run.score} pontos     #{run.tricks} manobras",0)
    b.draw_text(12,h-49,w-24,25,"↑ ↓: faixa   →: acelerar   A: salto   B: parar",0)
  end
end
