# Regional TM fallback, scoped to the native Team Star reward gate.
# Never repurpose IDs shared by other regions; keep the original item and checks if valid.
module PaldeaQAStarNativeTMs
  TAG="PaldeaQAStarNativeTM".freeze
  ROWS={
    [:TM062,:FOULPLAY].freeze=>[:PALDEA_STAR_TM062_FOUL_PLAY,"MT062"].freeze,
    [:TM038,:FLAMECHARGE].freeze=>[:PALDEA_STAR_TM038_FLAME_CHARGE,"MT038"].freeze,
    [:TM102,:GUNKSHOT].freeze=>[:PALDEA_STAR_TM102_GUNK_SHOT,"MT102"].freeze,
    [:TM079,:DAZZLINGGLEAM].freeze=>[:PALDEA_STAR_TM079_DAZZLING_GLEAM,"MT079"].freeze,
    [:TM167,:CLOSECOMBAT].freeze=>[:PALDEA_STAR_TM167_CLOSE_COMBAT,"MT167"].freeze,
    [:TM169,:DRACOMETEOR].freeze=>[:PALDEA_STAR_TM169_DRACO_METEOR,"MT169"].freeze
  }.freeze

  def self.valid?(item,id,move)
    item && item.id==id && item.is_TM? && item.field_use==3 &&
      item.move==move && item.has_flag?(TAG)
  end

  module MachineScope
    def machine(data,number,move)
      original=super
      return original if original
      return nil unless data.equal?(GameData::Item)
      row=PaldeaQAStarNativeTMs::ROWS[[number,move]]
      return nil unless row
      id=row[0]
      PaldeaQAStarNativeTMs.valid?(data.try_get(id),id,move) ? id : nil
    end

    def present_gift(crew=nil)
      verdict=super
      number,move=crew ? PaldeaStarfall::BASE_ITEMS.fetch(crew) : [PaldeaStarfall::FINAL_ITEM,PaldeaStarfall::FINAL_MOVE]
      id=machine(GameData::Item,number,move)
      count=id && $bag.quantity(id)
      Paldea02.note("STAR_QA_TM_RESULT #{crew || :finale} #{verdict.inspect} #{id.inspect} quantity=#{count.inspect}")
      verdict
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && defined?(PaldeaStarfall) && defined?(PaldeaGymBattleKit)
    native=PaldeaStarfall::BASE_ITEMS.values+[[PaldeaStarfall::FINAL_ITEM,PaldeaStarfall::FINAL_MOVE]]
    raise "changed Team Star reward contract" unless native.length==ROWS.length && native.all? { |pair| ROWS.key?(pair) }
    new_count=0
    ROWS.each do |(number,move),(id,label)|
      data=GameData::Item
      existing=data.try_get(id)
      if existing
        raise "unowned Team Star reward identity" unless valid?(existing,id,move)
        next
      end
      next if PaldeaStarfall.machine(data,number,move)
      made=PaldeaGymBattleKit.machine(id,TAG,label,move)
      next unless made
      raise "Team Star reward mismatch" unless valid?(data.try_get(id),id,move)
      new_count+=1
    end
    PaldeaStarfall.singleton_class.prepend(MachineScope) unless PaldeaStarfall.singleton_class.ancestors.include?(MachineScope)
    Paldea02.note("STAR_QA_TM_BIND_OK new=#{new_count}")
    true
  rescue StandardError=>e
    Paldea02.fail_at("STAR_QA_TM_BIND_FAIL",e)
    false
  end
end
PaldeaQAStarNativeTMs.bind!
