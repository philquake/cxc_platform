(function () {
	"use strict";
	/* Headline words rise in one after another (the text itself is unchanged). */
	var title = document.querySelector(".hero h1");
	if (title && document.documentElement.classList.contains("js")) {
		title.innerHTML = title.textContent.trim().split(/\s+/).map(function (word, i) {
			return '<span class="w" style="--i:' + i + '">' + word.replace(/&/g, "&amp;").replace(/</g, "&lt;") + "</span>";
		}).join(" ");
	}

	/* Exam countdown: days left and the lessons a week that finishes the biggest course (3 a day at most, as in the study plan). */
	var countdown = document.querySelector(".countdown");
	if (countdown) {
		countdown.hidden = false;
		var input = countdown.querySelector("input");
		var out = countdown.querySelector(".countdown-out");
		var lessons = parseInt(countdown.getAttribute("data-lessons"), 10);
		input.min = new Date(Date.now() + 864e5).toISOString().slice(0, 10);
		input.addEventListener("input", function () {
			var days = Math.ceil((new Date(input.value + "T00:00:00") - new Date().setHours(0, 0, 0, 0)) / 864e5);
			if (!input.value || !(days > 0)) { out.textContent = ""; return; }
			var perDay = lessons / days;
			out.textContent = days + " day" + (days === 1 ? "" : "s") + " to go. " + (perDay > 3
				? "That is tight: at 3 lessons a day you would cover " + days * 3 + " of the " + lessons + " lessons in the biggest course."
				: "About " + Math.max(1, Math.ceil(perDay * 7)) + " lessons a week finishes the biggest course (" + lessons + " lessons).");
		});
	}

	/* The shelf: each book opens on a sample question. answer is an index into options. */
	var BOOKS = [
		{ topic: "Hardware", course: "CSEC IT", cover: "accent", ink: "on-accent", question: "Which component carries out instructions and processes data?", options: ["Hard disk", "RAM", "Monitor", "CPU"], answer: 3, why: "The CPU (Central Processing Unit) is the processor. RAM and the hard disk only hold data.",
			art: '<rect x="12" y="12" width="24" height="24" rx="2"/><path d="M18 18h12v12H18zM18 12V5m6 7V5m6 7V5M18 43v-7m6 7v-7m6 7v-7M12 18H5m7 6H5m7 6H5m38-12h-7m7 6h-7m7 6h-7"/>' },
		{ topic: "Memory", course: "CSEC IT", cover: "incorrect", ink: "panel", question: "Which primary memory can the CPU both read from and write to?", options: ["RAM", "ROM", "DVD-ROM", "Hard disk"], answer: 0, why: "RAM is read and write memory. ROM is normally read only, and the other two are secondary storage.",
			art: '<path d="M4 14h40v18H4zM10 20h6v6h-6zm11 0h6v6h-6zm11 0h6v6h-6zM10 32v5m6-5v5m6-5v5m6-5v5m6-5v5"/>' },
		{ topic: "Networks", course: "CSEC IT", cover: "sky", ink: "on-accent", question: "Which device converts a computer's digital signal into an analogue signal for a telephone line?", options: ["Router", "Modem", "Switch", "Hub"], answer: 1, why: "A modem modulates digital data into an analogue signal, and demodulates it at the other end. A router forwards packets between networks; switches and hubs connect devices inside one network.",
			art: '<path d="M3 30h5V16h7v14h7V16h4c4 0 4 18 9 18s5-20 10-20"/>' },
		{ topic: "Spreadsheets", course: "CSEC IT", cover: "reef", ink: "panel", question: "Which reference stays the same when a formula is copied down and across?", options: ["B2", "B$2", "$B$2", "$B2"], answer: 2, why: "The $ sign locks what follows it. $B$2 locks both the column and the row, so it is an absolute reference.",
			art: '<path d="M6 8h36v32H6zM6 18h36M6 29h36M18 8v32M30 8v32"/><path d="M18 18h12v11H18z" fill="currentColor"/>' },
		{ topic: "Databases", course: "CSEC IT", cover: "accent", ink: "on-accent", question: "Which field is the best primary key for a table of students?", options: ["First name", "Student ID", "Form class", "Date of birth"], answer: 1, why: "A primary key must be unique for every record. Two students can share a name, a class or a birthday, but not an ID.",
			art: '<ellipse cx="24" cy="10" rx="16" ry="6"/><path d="M8 10v28c0 8 32 8 32 0V10M8 24c0 8 32 8 32 0"/>' },
		{ topic: "Security", course: "CSEC IT", cover: "on-accent", ink: "panel", question: "An email that looks like it is from your bank asks for your password. What is this called?", options: ["Encryption", "Phishing", "Backup", "Piracy"], answer: 1, why: "Phishing uses a fake message to trick someone into giving away private details.",
			art: '<path d="M12 21h24v20H12zM16 21v-6a8 8 0 0 1 16 0v6M24 29v5"/>' },
		{ topic: "Logic gates", course: "CAPE CS", cover: "reef", ink: "panel", question: "Which gate outputs 1 only when its two inputs are different?", options: ["AND", "OR", "NAND", "XOR"], answer: 3, why: "XOR is exclusive OR: one input or the other, but not both. OR also outputs 1 when both inputs are 1.",
			art: '<path d="M12 8c8 0 20 4 28 16-8 12-20 16-28 16 6-10 6-22 0-32M6 8c6 10 6 22 0 32M3 17h7M3 31h7"/>' },
		{ topic: "Pointers", course: "CAPE CS", cover: "accent", ink: "on-accent", question: "In C, what does &x give you?", options: ["The value of x", "The address of x", "A copy of x", "The size of x"], answer: 1, why: "& is the address-of operator. It gives the memory location where x is stored, which is what a pointer holds.",
			art: '<path d="M4 16h16v16H4zM30 16h14v16H30zM12 24h17m-5-5 5 5-5 5"/>' },
		{ topic: "Searching", course: "CAPE CS", cover: "incorrect", ink: "panel", question: "What must be true of a list before you use a binary search on it?", options: ["It is sorted", "It is short", "It has no repeats", "It holds numbers"], answer: 0, why: "Binary search throws away half the list at each step. That only works if the order tells you which half to keep.",
			art: '<circle cx="20" cy="20" r="13"/><path d="m30 30 13 13M14 24v-4m6 4v-8m6 8V12"/>' }
	];

	var shelf = document.querySelector(".books");
	var dialog = document.querySelector(".book-open");
	var card = dialog.querySelector(".q");
	var current;

	function showQuestion() {
		card.classList.remove("is-answered", "is-right", "is-wrong");
		card.querySelector(".q-text").textContent = current.question;
		card.querySelector(".q-verdict").textContent = card.querySelector(".q-why").textContent = "";
		var box = card.querySelector(".q-options");
		box.textContent = "";
		current.options.forEach(function (text, i) {
			var button = document.createElement("button");
			button.type = "button";
			button.className = "q-option";
			button.textContent = text;
			button.addEventListener("click", function () {
				var ok = i === current.answer;
				Array.prototype.forEach.call(box.children, function (o) { o.disabled = true; });
				box.children[current.answer].classList.add("is-correct");
				if (!ok) { button.classList.add("is-wrong"); }
				card.classList.add("is-answered", ok ? "is-right" : "is-wrong");
				card.querySelector(".q-verdict").textContent = ok ? "Correct." : "Not quite. The answer is " + current.options[current.answer] + ".";
				card.querySelector(".q-why").textContent = current.why;
				card.querySelector(".q-next").focus();
			});
			box.append(button);
		});
	}

	function openBook(book) {
		current = book;
		dialog.querySelector("#book-topic").textContent = book.topic;
		dialog.querySelector(".book-course").textContent = book.course + " sample question";
		dialog.querySelector("svg").innerHTML = book.art;
		showQuestion();
		dialog.showModal();
	}

	card.querySelector(".q-next").addEventListener("click", function () {
		showQuestion();
		card.querySelector(".q-option").focus();
	});
	dialog.querySelector(".book-close").addEventListener("click", function () { dialog.close(); });
	dialog.addEventListener("click", function (event) { if (event.target === dialog) { dialog.close(); } });

	/* lift is how far a book has slid down, in book heights; it springs towards its target. */
	var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
	var books = BOOKS.map(function (book, i) {
		var el = document.createElement("button");
		el.type = "button";
		el.className = "book";
		el.setAttribute("aria-label", book.topic + ", " + book.course + ": open a sample question");
		el.style.cssText = "--cover:var(--color-" + book.cover + ");--ink:var(--color-" + book.ink + ");z-index:" + i;
		el.innerHTML = '<span class="book-pages"></span><span class="book-spine"></span><span class="book-cover"><span class="book-label">' + book.topic + "<small>" + book.course + '</small></span><svg viewBox="0 0 48 48" aria-hidden="true">' + book.art + "</svg></span>";
		el.addEventListener("click", function () { openBook(book); });
		el.addEventListener("focus", function () { if (el.matches(":focus-visible")) { focused = i; move(); } });
		el.addEventListener("blur", function () { focused = -1; move(); });
		shelf.append(el);
		return { el: el, lift: still ? 0 : 1.3, speed: 0 };
	});
	var pointer = null, focused = -1, unit, small, running = false, last, started = performance.now();

	function layout() {
		var width = shelf.clientWidth, height = shelf.clientHeight;
		small = window.innerWidth <= 900;
		unit = small ? 148 : Math.min(width * 0.155, height * 0.72);
		books.forEach(function (b, i) {
			var along = i / (books.length - 1);
			b.w = unit * (small ? 1 : 0.74 + 0.36 * along);
			b.h = b.w * 1.36;
			b.x = small ? 16 + i * 112 : unit * 0.06 + along * (width - unit * 1.22);
			b.y = small ? height - b.h * 0.9 - 8 : height * 0.99 - b.h * (0.7 + 0.12 * along);
			b.el.style.width = b.w + "px";
			b.el.style.height = b.h + "px";
		});
		move();
	}

	function move() {
		if (running) { return; }
		running = true;
		last = performance.now();
		requestAnimationFrame(frame);
	}

	function frame(now) {
		var step = Math.min(0.05, (now - last) / 1000) / 4, elapsed = (now - started) / 1000, busy = elapsed < 1.2 && !still;
		last = now;
		books.forEach(function (b, i) {
			var off = pointer === null ? 0 : (b.x + b.w * 0.45 - pointer) / (unit * 0.62);
			var target = focused === i ? -0.45 : pointer === null ? 0 : -0.4 * Math.exp(-off * off);
			if (still) { b.lift = target; } else {
				if (elapsed < 0.25 + i * 0.05) { target = 1.3; }
				for (var k = 0; k < 4; k++) {
					b.speed += ((target - b.lift) * 80 - b.speed * 13) * step;
					b.lift += b.speed * step;
				}
				if (Math.abs(b.speed) > 0.002 || Math.abs(target - b.lift) > 0.002) { busy = true; }
			}
			b.el.style.transform = "translate3d(" + b.x + "px," + (b.y + b.lift * b.h) + "px,0) perspective(1500px) rotateY(31deg) rotateX(" + (-3 + b.speed * 2.4) + "deg)";
		});
		running = false;
		if (busy) { running = true; requestAnimationFrame(frame); }
	}

	shelf.addEventListener("pointermove", function (event) {
		pointer = event.clientX - shelf.getBoundingClientRect().left + shelf.scrollLeft;
		move();
	});
	shelf.addEventListener("pointerleave", function () { pointer = null; move(); });
	window.addEventListener("resize", layout);
	layout();
})();
