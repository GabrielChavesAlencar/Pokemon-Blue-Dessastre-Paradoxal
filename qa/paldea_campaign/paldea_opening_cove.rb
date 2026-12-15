# First contact in the lower cove; no capture, mount or Poké Ball is granted.
module PaldeaOpeningCove
  A=PaldeaOpeningStarter
  F=PaldeaOpeningFarewell
  C=PaldeaOpeningCapture
  MAP=8028
  NAME="Paldea: companion in the lower cove [QA]".freeze
  VARIANTS={"scarlet"=>:KORAIDON,"violet"=>:MIRAIDON}.freeze
  VERSION="poco_rescue_version".freeze
  FED="poco_rescue_sandwich".freeze
  ACTOR="poco_rescue_companion".freeze

  def self.companion(global)
    rows=A.current_state(global)
    VARIANTS[rows[VERSION]]
  end

  def self.fed?(global)
    rows=A.current_state(global)
    c=companion(global)
    C.finished?(global) && c && rows[FED]==true && rows[ACTOR]==c.to_s
  end

  def self.contact(global:,bag:,map:,event:,id:,edition:,species_available:,accept:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME)
    return :tutorial_required unless C.finished?(global)
    return :busy if @inside
    rows=A.current_state(global)
    stored=rows[VERSION]
    return :edition_conflict if stored && edition && stored!=edition
    chosen=stored || edition
    species=VARIANTS[chosen]
    return :edition_required unless species && species_available.call(species)
    return :already_fed if fed?(global)
    @inside=true
    begin
      return :missing_sandwich unless bag.quantity(F::ITEM)==1
      return :postponed unless accept.call(species)
      return :state_changed unless A.current_state(global)==rows && bag.quantity(F::ITEM)==1
      pockets=bag.pockets
      copy=Marshal.load(Marshal.dump(pockets))
      begin
        unless bag.remove(F::ITEM,1) && bag.quantity(F::ITEM)==0
          pockets.replace(copy)
          return :delivery_failed
        end
        next_rows=rows.merge(VERSION=>chosen,ACTOR=>species.to_s,FED=>true).freeze
        global.instance_variable_set(A::STORE,next_rows)
      rescue StandardError
        pockets.replace(copy)
        return :delivery_failed
      end
      :fed
    ensure
      @inside=false
    end
  end
end
