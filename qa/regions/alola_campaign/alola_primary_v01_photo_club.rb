# frozen_string_literal: true
require_relative "alola_primary_v01_iki_grand_trial"

module BlueAlolaV01PhotoClub
  T=BlueAlolaV01IkiGrandTrial
  L=BlueAlolaPrimaryV01Lab
  X=BlueAlolaV01Route2Beach
  FIELD=:@blue_alola_v01_hauoli_photo
  CLUB=6098
  CITY=6001
  PHASES=%w[new introduced photographed invited].freeze
  PORTS={
    into_club:[CITY,[86,51],15,[35,21],[35,22],8,"Alola V01: Entrada do Photo Club",[0,CLUB,8,16,8,0]],
    into_city:[CLUB,[25,18],1,[8,17],[8,16],2,"Alola V01: Saida do Photo Club",[0,CITY,35,22,2,0]],
  }.freeze
  ROWS={
    reception:[CLUB,[25,18],2,[8,5],[8,6],8,"Alola V01: Recepcao do Photo Club","AlolaV01LillieKanto"],
    photo:[CLUB,[25,18],3,[19,7],[19,8],8,"Alola V01: Primeira fotografia","AlolaV01KukuiKanto"],
    meet_hau:[CITY,[86,51],16,[37,22],[37,23],8,"Alola V01: Hau sugere Mantine Surf","NPC_USUM_Hau"],
  }.freeze

  class << self
    attr_reader :outcome
    def say(message); pbMessage(message.dup); end
    def ask(mon); pbConfirmMessage("Quer tirar a primeira foto com #{mon.name}?"); end

    def state
      h=T.state
      return nil unless h && h["hala_trial"]=="finished"
      row=$PokemonGlobal.instance_variable_get(FIELD)
      return h.merge("photo_phase"=>"new","photo_subject"=>nil).freeze if row.nil?
      return nil unless row.is_a?(Hash) && PHASES.drop(1).include?(row["photo_phase"])
      subject=row["photo_subject"]
      if row["photo_phase"]=="introduced"
        return nil unless subject.nil?
      else
        return nil unless subject.is_a?(Array) && subject.length==2 && subject[0].is_a?(Symbol) &&
          subject[1].is_a?(Integer) && subject[1]>=0 && GameData::Species.exists?(subject[0])
      end
      row if row==h.merge("photo_phase"=>row["photo_phase"],"photo_subject"=>subject)
    end

    def commands(key)
      [[12,"BlueAlolaV01PhotoClub.#{key}?"],PORTS.fetch(key).last,[],[]]
    end

    def exact_page?(event,key)
      _,_,_,tile,_,_,name,_=PORTS.fetch(key)
      p=event && event.pages.first
      event && [event.name,event.x,event.y]==[name,*tile] && event.pages.length==1 &&
        p.trigger==0 && p.graphic.opacity==0 &&
        L.exact_commands?(p.list,[111,201,412,0],commands(key))
    end

    def ready?
      a,b=["Data/Map6001.rxdata","Data/Map6098.rxdata"]
      return false unless File.file?(a) && File.file?(b)
      stamp=[a,b].map { |f| [File.size(f),File.mtime(f)] }
      return @ready if stamp==@stamp
      city,club=[a,b].map { |f| load_data(f) }
      @ready=!!([city.width,city.height,club.width,club.height]==[86,51,25,18] &&
        city.tileset_id!=club.tileset_id && club.encounter_list.empty? &&
        exact_page?(city.events[15],:into_club) && exact_page?(club.events[1],:into_city))
      @stamp=stamp
      @ready
    rescue Errno::ENOENT,TypeError,NoMethodError,ArgumentError
      false
    end

    def port?(key)
      return false unless state && ready?
      *actor,_=PORTS.fetch(key)
      event=X.actor(*actor)
      event && L.exact_commands?(event.list,[111,201,412,0],commands(key))
    end
    def into_club?; port?(:into_club); end
    def into_city?; port?(:into_city); end

    def owns?(key)
      map,dim,id,tile,stand,face,name,sprite=ROWS.fetch(key)
      e=X.actor(map,dim,id,tile,stand,face,name)
      e && L.actor?(id,name,*tile,sprite) &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PhotoClub.#{key}"],[]])
    end

    def reception
      mark=state
      @outcome=:unavailable
      return unless mark && ready? && owns?(:reception)
      case mark["photo_phase"]
      when "new"
        say("Bem-vindo ao Alola Photo Club! Escolha um companheiro e vá até o estúdio para a primeira foto.")
        return unless state==mark && owns?(:reception)
        $PokemonGlobal.instance_variable_set(FIELD,mark.merge("photo_phase"=>"introduced").freeze)
        @outcome=:introduced
      else
        say("O estúdio fica à direita da recepção.")
        @outcome=:reminder
      end
    end

    # A temporary rendered shot, not an OS screenshot or external file.
    # The story receipt records only the photographed Pokémon and its form.
    def capture(mon)
      view=Viewport.new(0,0,Graphics.width,Graphics.height)
      view.z=99_990
      creature=PokemonSprite.new(view)
      creature.setPokemonBitmap(mon)
      return false unless creature.bitmap && creature.bitmap.width.positive?
      creature.x=Graphics.width/2-creature.bitmap.width/2
      creature.y=Graphics.height/2-creature.bitmap.height/2
      Graphics.update
      frame=Graphics.snap_to_bitmap
      return false unless frame && frame.width==Graphics.width && frame.height==Graphics.height
      preview=Sprite.new(view)
      preview.bitmap=frame
      preview.z=10
      pbWait(0.75)
      true
    ensure
      preview&.dispose
      frame&.dispose
      creature&.dispose
      view&.dispose
    end

    def photo
      mark=state
      @outcome=:unavailable
      return unless mark && ready? && owns?(:photo)
      if ["photographed","invited"].include?(mark["photo_phase"])
        @outcome=:already_taken
        return
      end
      return unless mark["photo_phase"]=="introduced"
      mon=$player.party.find { |p| !p.egg? }
      return @outcome=:no_subject unless mon
      return @outcome=:declined unless ask(mon)
      return unless owns?(:photo) && state==mark && capture(mon) && owns?(:photo) && state==mark
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("photo_phase"=>"photographed",
        "photo_subject"=>[mon.species,mon.form].freeze).freeze)
      say("Sua primeira foto com #{mon.name} está pronta!")
      @outcome=:photographed
    end

    def meet_hau
      mark=state
      @outcome=:unavailable
      return unless mark && ready? && owns?(:meet_hau)
      return @outcome=:already_invited if mark["photo_phase"]=="invited"
      return unless mark["photo_phase"]=="photographed"
      say("Hau: Vamos até a Praia Big Wave! Dá para chegar a Akala nas costas de Mantine.")
      return unless owns?(:meet_hau) && state==mark
      $PokemonGlobal.instance_variable_set(FIELD,mark.merge("photo_phase"=>"invited").freeze)
      @outcome=:invited
    end
  end
end
