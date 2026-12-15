# Approved upper Grotto handoff and Nemona's one-time gift, QA only.
module PaldeaOpeningLedge
  G=PaldeaOpeningGrotto
  C=G::V::C
  A=G::A
  F=G::F
  MAP=8028
  NEMONA="Paldea: Nemona at upper grotto ledge [QA]".freeze
  DROP="Paldea: one-way drop to lighthouse road [QA]".freeze
  GIFT="poco_nemona_swift_tm032".freeze
  TM=:TM032
  MOVE=:SWIFT

  def self.complete?(global)
    G.rescued?(global) && A.current_state(global)[GIFT]==true
  end

  def self.consume_rescue(global:,map:,event:,id:,scene:)
    return false unless map && map.map_id==G::MAP && F.owner?(map,event,id,G::ROLES.last)
    return false if complete?(global)
    result=G.record(global:global,map:map,event:event,id:id,index:3,scene:scene)
    [:advanced,:already_seen].include?(result) && G.rescued?(global)
  end

  def self.rescue_exit?(id,event)
    consume_rescue(global:$PokemonGlobal,map:$game_map,event:event,id:id,scene:method(:show_rescue))
  end

  def self.show_rescue(index,species)
    return false unless G.show(index,species)
    name=GameData::Species.get(species).name
    pbMessage("#{name} leva você para fora da gruta. Nemona chama do outro lado da passagem!")
    true
  end

  def self.gift(global:,bag:,map:,event:,id:,item_move:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NEMONA)
    return :rescue_required unless G.rescued?(global)
    return :already_given if complete?(global)
    return :wrong_item unless item_move.call(TM)==MOVE
    return :bag_full unless bag.can_add?(TM,1)
    previous=bag.quantity(TM)
    pockets=bag.pockets
    copy=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(TM,1) && bag.quantity(TM)==previous+1
        pockets.replace(copy)
        return :bag_full
      end
      global.instance_variable_set(A::STORE,A.current_state(global).merge(GIFT=>true).freeze)
    rescue StandardError
      pockets.replace(copy)
      return :delivery_failed
    end
    :given
  end

  def self.on_nemona(id,event)
    result=gift(global:$PokemonGlobal,bag:$bag,map:$game_map,event:event,id:id,
      item_move:->(key) {
        item=GameData::Item.try_get(key)
        item.move if item && item.is_machine?
      })
    case result
    when :given
      pbMessage("Nemona: Que susto! Pegue esta TM032. Ela ensina Swift. Vamos seguir pela trilha até o farol.")
    when :bag_full
      pbMessage("Nemona: Guardei a TM032. Abra espaço na Bolsa e fale comigo de novo.")
    end
    result
  end

  def self.drop_ready?(global,map,event,id)
    map && map.map_id==MAP && F.owner?(map,event,id,DROP) && complete?(global)
  end

  def self.drop?(id,event)
    drop_ready?($PokemonGlobal,$game_map,event,id) &&
      pbMessage("Descer para a trilha do farol?",["Sim","Não"],2)==0
  end
end
