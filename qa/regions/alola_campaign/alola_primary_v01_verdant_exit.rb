# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_post_recon"

# Ilima grants the story permission after the cave trial and the conversation
# with the Ultra Recon Squad. This state is independent of wild catches.
module BlueAlolaV01VerdantExit
  OFFER=BlueAlolaV01VerdantOffer
  RECON=BlueAlolaV01VerdantPostRecon
  SCHOOL=BlueAlolaV01School
  KEY="alola:usum:verdant:ilima_route3_release"
  FIELD=:@blue_alola_v01_verdant_route3_release
  LINE="Ilima: A prova terminou. Agora você pode seguir para a Rota 3."
  REVISIT="Ilima: O caminho para a Rota 3 está liberado."

  def self.state
    base=SCHOOL.seal(KEY)
    recon=RECON.state
    return nil unless base && recon && recon["seen"] && base["edition"]==recon["edition"]
    saved=$PokemonGlobal.instance_variable_get(FIELD)
    return base.merge("released"=>false).freeze if saved.nil?
    saved if saved==base.merge("released"=>true)
  end

  def self.handle_offer
    current=state
    return :unavailable unless current && OFFER.actor? && OFFER.verified_gallery?
    if current["released"]
      OFFER.say(REVISIT)
      return :already_released
    end
    OFFER.say(LINE)
    return :unavailable unless OFFER.actor? && state==current
    $PokemonGlobal.instance_variable_set(FIELD,current.merge("released"=>true).freeze)
    :released
  end
end
