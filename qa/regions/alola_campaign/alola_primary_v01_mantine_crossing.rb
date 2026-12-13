# frozen_string_literal: true
require_relative "alola_primary_v01_photo_club"
require_relative "alola_primary_v01_mantine_course"

module BlueAlolaV01MantineCrossing
  P=BlueAlolaV01PhotoClub
  B=BlueAlolaV01BigWaveSkull
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  COURSE=BlueAlolaV01MantineCourse
  FIELD=:@blue_alola_v01_first_mantine_crossing
  MANTINE="Followers/MANTINE"
  PORTS={
    boards:[6035,[46,43],7,[10,17],[11,17],4,"Alola V01: Mantine de Big Wave",[0,6041,9,22,6,0]],
    into_city:[6041,[42,35],1,[29,34],[29,33],2,"Alola V01: Praia de Heahea para cidade",[0,6002,16,21,6,0]],
    into_beach:[6002,[88,40],1,[15,21],[16,21],4,"Alola V01: Cidade de Heahea para praia",[0,6041,29,33,8,0]],
  }.freeze

  class << self
    attr_reader :outcome

    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Quer fazer a primeira travessia de Mantine Surf até Akala?"); end
    def course; COURSE.play; end

    def state
      source=P.state
      skull=B.state
      return nil unless source && source["photo_phase"]=="invited" && skull && skull["won"]
      value=$PokemonGlobal.instance_variable_get(FIELD)
      return source.merge("mantine"=>"untrained","score"=>0,"bp"=>0).freeze if value.nil?
      return nil unless value.is_a?(Hash)
      status=value["mantine"]
      score=value["score"]
      earned=value["bp"]
      return nil unless ["trained","sailed"].include?(status) && score.is_a?(Integer) && earned.is_a?(Integer) &&
        ((status=="trained" && score==0 && earned==0) ||
          (status=="sailed" && score>=0 && (0..15).cover?(earned)))
      value if value==source.merge("mantine"=>status,"score"=>score,"bp"=>earned)
    end

    def params(key)
      [[12,"BlueAlolaV01MantineCrossing.#{key}?"],PORTS.fetch(key).last,[],[]]
    end

    def exact_page?(event,key)
      _,_,_,tile,_,_,name,_=PORTS.fetch(key)
      e=event
      page=e && e.pages.first
      e && [e.x,e.y,e.name]==[*tile,name] && e.pages.length==1 && page.trigger==0 &&
        page.graphic.character_name==(key==:boards ? MANTINE : "AlolaV01LillieKanto") &&
        page.graphic.opacity==(key==:boards ? 255 : 0) &&
        L.exact_commands?(page.list,[111,201,412,0],params(key))
    end

    def ready?
      files=[6035,6041,6002].map { |id| "Data/Map#{id}.rxdata" }
      return false unless files.all? { |f| File.file?(f) }
      stamp=files.map { |f| [File.size(f),File.mtime(f)] }
      return @ready if stamp==@stamp
      origin,beach,city=files.map { |f| load_data(f) }
      @ready=!!([origin.width,origin.height,beach.width,beach.height,city.width,city.height]==[46,43,42,35,88,40] &&
        [origin,beach,city].map(&:tileset_id).uniq.length==1 &&
        exact_page?(origin.events[7],:boards) && exact_page?(beach.events[1],:into_city) &&
        exact_page?(city.events[1],:into_beach) && beach.events[2] && [beach.events[2].x,beach.events[2].y]==[40,25])
      @stamp=stamp
      @ready
    rescue Errno::ENOENT,TypeError,NoMethodError,ArgumentError
      false
    end

    def actual_port(key)
      return nil unless ready?
      *actor,_=PORTS.fetch(key)
      e=X.actor(*actor)
      e && L.exact_commands?(e.list,[111,201,412,0],params(key)) && e
    end

    def lesson
      mark=state
      @outcome=:unavailable
      return unless mark && ready? && lesson_actor?
      say("Instrutor: Mude de faixa para fugir dos obstáculos. Use A para pular perto das ondas e esquerda ou direita no ar para fazer manobras.")
      return unless state==mark && lesson_actor?
      if mark["mantine"]=="untrained"
        $PokemonGlobal.instance_variable_set(FIELD,mark.merge("mantine"=>"trained").freeze)
        @outcome=:trained
      else
        @outcome=:reminder
      end
    end

    def lesson_actor?
      label="Alola V01: Instrutor Mantine Surf"
      e=X.actor(6035,[46,43],6,[24,19],[24,20],8,label)
      e && L.actor?(6,label,24,19,"AlolaV01KukuiKanto") &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01MantineCrossing.lesson"],[]])
    end

    def boards?
      @outcome=:unavailable
      mark=state
      return false unless mark && mark["mantine"]=="trained" && !@surfing && actual_port(:boards)
      unless ask
        @outcome=:declined
        return false
      end
      return false unless state==mark && actual_port(:boards)
      begin
        @surfing=true
        r=course
        if !r || !r.completed
          @outcome=:cancelled
          return false
        end
        return false unless state==mark && actual_port(:boards) && r.score.is_a?(Integer) && r.score>=0 &&
          r.time.positive? && r.time<=COURSE::MAX_TIME
        amount=[1+r.score/300,15].min
        old=$player.battle_points
        $player.battle_points=old+amount
        got=$player.battle_points-old
        $PokemonGlobal.instance_variable_set(FIELD,mark.merge("mantine"=>"sailed","score"=>r.score,"bp"=>got).freeze)
        say("Travessia concluída! Pontos: #{r.score}. Você recebeu #{got} PB.")
        @outcome=:sailed
        true
      ensure
        @surfing=false
      end
    end

    def into_city?
      st=state
      story_ready=!defined?(BlueAlolaV01HeaheaStory) || BlueAlolaV01HeaheaStory.visited_beach?
      !!(st && st["mantine"]=="sailed" && story_ready && actual_port(:into_city))
    end

    def into_beach?
      st=state
      !!(st && st["mantine"]=="sailed" && actual_port(:into_beach))
    end
  end
end
