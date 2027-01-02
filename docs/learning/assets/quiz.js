// 選ぶ問題: <div class="quiz" data-answer="2"> の中の .choices ボタン。番号は1から。
// 並べる問題: <div class="quiz" data-order> のボタンに data-place="正しい順番" を付ける。
// 解説は data-explain に書く。
for (const quiz of document.querySelectorAll(".quiz")) {
  const buttons = [...quiz.querySelectorAll(".choices button")];
  const labels = buttons.map((button) => button.textContent);
  const feedback = document.createElement("p");
  feedback.className = "feedback";
  feedback.setAttribute("role", "status");
  const again = document.createElement("button");
  again.type = "button";
  again.className = "again";
  again.textContent = "もう一度";
  again.hidden = true;
  quiz.append(feedback, again);

  const ordering = "order" in quiz.dataset;
  let placed = [];

  const finish = (correct) => {
    for (const button of buttons) button.disabled = true;
    feedback.textContent = `${correct ? "正解です。" : "違います。"}${quiz.dataset.explain}`;
    again.hidden = false;
  };

  const place = (button) => {
    placed.push(button);
    button.disabled = true;
    button.textContent = `${placed.length}位　${labels[buttons.indexOf(button)]}`;
    if (placed.length < buttons.length) return;
    placed.forEach((b, i) => b.classList.add(Number(b.dataset.place) === i + 1 ? "right" : "wrong"));
    finish(placed.every((b, i) => Number(b.dataset.place) === i + 1));
  };

  const choose = (button) => {
    const correct = buttons.indexOf(button) + 1 === Number(quiz.dataset.answer);
    button.classList.add("wrong");
    const right = buttons[Number(quiz.dataset.answer) - 1];
    right.classList.remove("wrong");
    right.classList.add("right");
    finish(correct);
  };

  for (const button of buttons) {
    button.type = "button";
    button.addEventListener("click", () => (ordering ? place(button) : choose(button)));
  }
  again.addEventListener("click", () => {
    placed = [];
    buttons.forEach((button, i) => {
      button.disabled = false;
      button.textContent = labels[i];
      button.classList.remove("right", "wrong");
    });
    feedback.textContent = "";
    again.hidden = true;
    buttons[0].focus();
  });
}
