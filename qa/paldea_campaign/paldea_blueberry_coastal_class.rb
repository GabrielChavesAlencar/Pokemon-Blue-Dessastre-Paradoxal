# First outdoor lesson: show a local Alolan form caught after enrolment in the class.
module PaldeaBlueberryCoastalClass
  B=PaldeaBlueberryOpening
  A=B::A
  F=B::F
  MAP=8083
  STATE="paldea.story.indigo_disk.coastal_class.v1".freeze
  ALOLAN=[:DIGLETT,:DUGTRIO,:GRIMER,:MUK,:EXEGGCUTOR].freeze

  def self.open?(global,bag)
    B.completed_intro?(global) && B.phase(global)==:oriented && bag && bag.has?(B::CARD)
  end

  def self.place?(kind,map,event,id,hero)
    spec=BLUE_PALDEA_BB_COASTAL_LOCATIONS[kind]
    return false unless spec && map && hero
    mid,xy,label=spec
    map.map_id==mid && [hero.x,hero.y]==xy && F.owner?(map,event,id,label)
  end

  def self.lesson(global)
    state=A.current_state(global)[STATE]
    return nil if state.nil?
    raise ArgumentError,"Invalid Coastal class state" unless state.is_a?(Hash) &&
      state.keys.sort==[:completed,:enrolled_at,:existing] && [true,false].include?(state[:completed]) &&
      state[:enrolled_at].is_a?(Integer) && state[:enrolled_at]>0 && state[:existing].is_a?(Array) &&
      state[:existing].all? { |id| id.is_a?(Integer) }
    state
  end

  def self.qualifies?(mon,player,task)
    return false unless mon && !mon.egg? && mon.owner.id==player.id && mon.form==1 && ALOLAN.include?(mon.species)
    data=GameData::Species.get_species_form(mon.species,1)
    data && data.form==1 && mon.obtain_map==MAP && mon.obtain_method==0 && mon.timeReceived.to_i>=task.fetch(:enrolled_at) &&
      !task.fetch(:existing).include?(mon.personalID)
  end

  def self.interact(global:,map:,event:,id:,hero:,player:,bag:,now:,present:,still_here:)
    return :wrong_owner unless place?(:teacher,map,event,id,hero) && still_here.call
    return :locked unless open?(global,bag)
    return :invalid unless player && now.is_a?(Integer) && now>0
    prior=A.current_state(global)
    state=lesson(global)
    return :already_done if state && state[:completed]
    if state
      found=player.party.find { |mon| qualifies?(mon,player,state) }
      return :still_searching unless found
      return :declined unless present.call(:credit,found)==true
      target=state.merge(completed:true).freeze
    else
      return :declined unless present.call(:assignment,nil)==true
      existing=player.party.map(&:personalID).uniq.freeze
      target={completed:false,enrolled_at:now,existing:existing}.freeze
    end
    return :wrong_owner unless still_here.call && place?(:teacher,map,event,id,hero) && A.current_state(global)==prior
    global.instance_variable_set(A::STORE,prior.merge(STATE=>target).freeze)
    target[:completed] ? :credited : :assigned
  end

  def self.live(id,event)
    {global:$PokemonGlobal,map:$game_map,event:event,id:id,hero:$game_player,bag:$bag}
  end

  def self.transfer?(id,event,kind)
    here=$game_map
    [:from_plaza,:return].include?(kind) && place?(kind,here,event,id,$game_player) &&
      !$game_temp.in_battle && !$game_temp.player_transferring && open?($PokemonGlobal,$bag)
  end

  def self.teacher(id,event)
    here=$game_map
    result=interact(**live(id,event),player:$player,now:Time.now.to_i,
      still_here:-> { $game_map.equal?(here) && !$game_temp.in_battle && !$game_temp.player_transferring },
      present:->(which,mon) {
        if which==:assignment
          pbMessage("Professor: Bem-vindo à aula de campo. Capture uma forma de Alola aqui no Bioma Costeiro e volte para me mostrar.")
        else
          pbMessage("Professor: Ótimo trabalho. Essa forma de Alola veio daqui do Terário. Aula concluída!")
        end
        true
      })
    pbMessage("Professor: Traga na sua equipe uma forma de Alola capturada aqui depois que a aula começou.") if result==:still_searching
    result
  end
end
